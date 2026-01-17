from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from fastapi.responses import FileResponse
from jinja2 import Template
from sqlalchemy.orm import Session
import uuid
import os
from pathlib import Path
from typing import Dict, Any
from datetime import datetime
import logging

from src.doc_handler.db.session import get_db, init_db
from src.doc_handler.db.models import Document, AuditLog, Template as TemplateModel
from src.doc_handler.core.schemas import TokenData, DocumentRenderRequest, DocumentRenderRequestV1
from src.doc_handler.core.dependencies import get_current_user
from src.doc_handler.api.v1 import users
from src.doc_handler.api.v1 import templates
from src.doc_handler.api.routes import tasks
from src.doc_handler.renderers import RendererFactory
from src.doc_handler.renderers.pdf_renderer import PdfRenderer
from typing import Union

logger = logging.getLogger(__name__)


app = FastAPI(
    title="doc_handler API",
    description="Content generation and rendering service",
    version="0.1.0"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins for demo purposes
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize database on startup
@app.on_event("startup")
def startup():
    init_db()
    
    # Initialize font cache for PDF rendering
    try:
        logger.info("Initializing PDF font cache...")
        PdfRenderer.initialize_font_cache(enable_preload=True)
        stats = PdfRenderer.get_font_cache_stats()
        logger.info(f"Font cache ready: {stats}")
    except Exception as e:
        logger.warning(f"Failed to initialize font cache: {e}. PDF rendering will work but may be slower.")

# Include routers
app.include_router(users.router)
app.include_router(templates.router)
app.include_router(tasks.router)

# Import monitoring router
from src.doc_handler.api.routes import monitoring
app.include_router(monitoring.router)

# Directory to store generated files. When running in Docker the WORKDIR is /app
GENERATED_DIR = Path(os.environ.get("GENERATED_DIR", "/app/generated"))
GENERATED_DIR.mkdir(parents=True, exist_ok=True)


class RenderRequest(BaseModel):
    template: str
    data: Dict[str, Any] = {}


@app.get("/", tags=["health"])
def health():
    return {"status": "ok"}


@app.post("/v1/render", tags=["render"])
def render(
    req: Union[DocumentRenderRequest, DocumentRenderRequestV1],
    current_user: TokenData = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Render template in specified format (HTML, DOCX, or PDF).
    
    Supports both Week 3+ format (template string) and backward compatible
    Week 1-2 format (template_id from database).
    
    **Week 3+ Format:**
    ```json
    {
      "template": "<p>{{name}}</p>",
      "data": {"name": "World"},
      "format": "html"
    }
    ```
    
    **Week 1-2 Format (Deprecated):**
    ```json
    {
      "template_id": 123,
      "data": {"name": "World"},
      "output_format": "html"
    }
    ```
    
    Requires authentication. Generates a Document record and audit log entry.
    
    Args:
        req: Either DocumentRenderRequest or DocumentRenderRequestV1
        current_user: Current authenticated user (from JWT token)
        db: Database session
        
    Returns:
        Dict with status, filename, format, download_url, and document_id
    """
    try:
        # Handle backward compatibility: convert V1 format to V2 format
        if isinstance(req, DocumentRenderRequestV1):
            # Fetch template from database
            template_obj = db.query(TemplateModel).filter(
                TemplateModel.id == req.template_id,
                TemplateModel.is_active == True
            ).first()
            
            if not template_obj:
                raise HTTPException(status_code=404, detail="Template not found")
            
            # Use template_text field (Jinja2 string)
            template_str = template_obj.template_text
            format_str = req.output_format or "html"
        else:
            # V2 format: already have template and format
            template_str = req.template
            format_str = req.format
        
        # Get appropriate renderer for format
        renderer = RendererFactory.get_renderer(format_str)
        
        # Render document
        document_bytes = renderer.render(template_str, req.data)
        
        # Generate filename with correct extension
        extension = renderer.get_extension()
        filename = f"{uuid.uuid4().hex}.{extension}"
        out_path = GENERATED_DIR / filename
        
        # Save file
        with open(out_path, "wb") as f:
            f.write(document_bytes)
        
        file_size = out_path.stat().st_size
        
        # Create document record in database
        template_id = req.template_id if isinstance(req, DocumentRenderRequestV1) else None
        document = Document(
            template_id=template_id,  # Reference template if used
            filename=filename,
            output_format=format_str,
            storage_path=str(out_path),
            file_size=file_size,
            generated_by=current_user.user_id,
            is_encrypted=False,
        )
        db.add(document)
        db.flush()  # Get document ID before commit
        
        # Create audit log entry
        audit_log = AuditLog(
            user_id=current_user.user_id,
            action="render",
            resource_type="document",
            resource_id=document.id,
            details={
                "filename": filename,
                "format": format_str,
                "file_size": file_size,
                "api_version": "v1" if isinstance(req, DocumentRenderRequestV1) else "v2",
            },
        )
        db.add(audit_log)
        db.commit()

        return {
            "status": "success",
            "document_id": document.id,
            "filename": filename,
            "format": format_str,
            "file_size": file_size,
            "download_url": f"/v1/download/{filename}",
        }
    except HTTPException:
        raise
    except ValueError as e:
        # Renderer factory raises ValueError for unsupported format
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Render error: {str(e)}")


@app.get("/v1/download/{filename}", tags=["download"])
def download(
    filename: str,
    current_user: TokenData = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Download a previously generated document.
    
    Requires authentication. Logs audit entry for download access.
    
    Args:
        filename: Filename of document to download
        current_user: Current authenticated user (from JWT token)
        db: Database session
        
    Returns:
        FileResponse with document file
    """
    safe_path = (GENERATED_DIR / filename).resolve()
    try:
        # Ensure the file is inside the generated directory (path traversal protection)
        if not str(safe_path).startswith(str(GENERATED_DIR.resolve())):
            raise HTTPException(status_code=400, detail="Invalid filename")
        if not safe_path.exists():
            raise HTTPException(status_code=404, detail="File not found")
        
        # Find document in database and check permissions
        document = db.query(Document).filter(Document.filename == filename).first()
        if not document:
            raise HTTPException(status_code=404, detail="Document not found")
        
        # Log download access
        audit_log = AuditLog(
            user_id=current_user.user_id,
            action="download",
            resource_type="document",
            resource_id=document.id,
            details={
                "filename": filename,
            },
        )
        db.add(audit_log)
        db.commit()
        
        # Get MIME type based on format
        mime_types = {
            "html": "text/html; charset=utf-8",
            "pdf": "application/pdf",
            "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        }
        media_type = mime_types.get(document.output_format, "application/octet-stream")
        
        return FileResponse(path=str(safe_path), filename=filename, media_type=media_type)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Download error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
