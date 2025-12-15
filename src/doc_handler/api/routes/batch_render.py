"""
Batch Rendering API Routes

Endpoints:
- POST /v1/render-batch - Submit batch rendering job
- GET /v1/render-batch/{batch_id}/progress - Get progress
- GET /v1/render-batch/{batch_id}/result - Get final result
- GET /v1/render-batch/{batch_id}/status - Get batch status
- DELETE /v1/render-batch/{batch_id} - Cancel/cleanup batch
"""

import logging
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, HTTPException, BackgroundTasks
from fastapi.responses import StreamingResponse, JSONResponse

from src.doc_handler.core.batch_renderer import (
    BatchRenderer,
    DocumentRenderJob,
    create_batch_renderer,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1", tags=["batch-rendering"])

# Global batch renderer instance
_batch_renderer: Optional[BatchRenderer] = None


def get_batch_renderer() -> BatchRenderer:
    """Get or create batch renderer instance"""
    global _batch_renderer
    if _batch_renderer is None:
        _batch_renderer = create_batch_renderer(max_concurrent=5)
    return _batch_renderer


class BatchRenderRequest:
    """Request model for batch rendering"""
    
    def __init__(self, documents: List[Dict[str, Any]]):
        """
        Initialize request
        
        Args:
            documents: List of document jobs
        """
        self.documents = [
            DocumentRenderJob(
                doc_id=doc.get("doc_id", f"doc-{i}"),
                template_name=doc.get("template_name"),
                template_data=doc.get("template_data", {}),
                format_type=doc.get("format_type", "html"),
                output_path=doc.get("output_path")
            )
            for i, doc in enumerate(documents)
        ]


@router.post("/render-batch")
async def submit_batch_render(request: Dict[str, Any],
                             background_tasks: BackgroundTasks):
    """
    Submit a batch rendering job
    
    Request body:
    {
        "documents": [
            {
                "doc_id": "doc-1",
                "template_name": "template.html",
                "template_data": {"key": "value"},
                "format_type": "html|pdf|docx"
            },
            ...
        ]
    }
    
    Returns:
    {
        "batch_id": "uuid",
        "status": "processing",
        "total_documents": 5,
        "message": "Batch submitted for processing"
    }
    """
    try:
        # Validate request
        if not request.get("documents"):
            raise HTTPException(
                status_code=400,
                detail="No documents provided"
            )
        
        # Create batch request
        batch_request = BatchRenderRequest(request["documents"])
        
        if not batch_request.documents:
            raise HTTPException(
                status_code=400,
                detail="Could not parse documents"
            )
        
        # Get batch renderer
        renderer = get_batch_renderer()
        
        # Define rendering function (will be implemented based on format)
        async def render_document(doc: DocumentRenderJob):
            """Render a single document"""
            # TODO: Implement actual rendering based on format
            # For now, return placeholder
            return f"/output/{doc.doc_id}.{doc.format_type}", 1024
        
        # Submit batch for rendering
        batch_id = await renderer.render_batch(
            batch_request.documents,
            render_document
        )
        
        return {
            "batch_id": batch_id,
            "status": "processing",
            "total_documents": len(batch_request.documents),
            "message": "Batch submitted for processing"
        }
    
    except Exception as e:
        logger.error(f"Error submitting batch: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Error submitting batch: {str(e)}"
        )


@router.get("/render-batch/{batch_id}/progress")
async def get_batch_progress(batch_id: str):
    """
    Get progress of a batch rendering job
    
    Returns:
    {
        "batch_id": "uuid",
        "completed": 3,
        "total": 5,
        "percentage": 60,
        "failed": 0,
        "elapsed_seconds": 15.5,
        "estimated_remaining": 10.3
    }
    """
    try:
        renderer = get_batch_renderer()
        progress = renderer.get_batch_progress(batch_id)
        
        if progress is None:
            raise HTTPException(
                status_code=404,
                detail=f"Batch {batch_id} not found"
            )
        
        return progress
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting batch progress: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Error getting batch progress: {str(e)}"
        )


@router.get("/render-batch/{batch_id}/result")
async def get_batch_result(batch_id: str):
    """
    Get final result of a batch rendering job
    
    Returns:
    {
        "batch_id": "uuid",
        "status": "completed|failed",
        "created_at": "2024-12-07T10:30:00",
        "completed_at": "2024-12-07T10:30:45",
        "total_documents": 5,
        "successful": 5,
        "failed": 0,
        "skipped": 0,
        "total_render_time": 45.2,
        "average_render_time": 9.04,
        "documents": [
            {
                "doc_id": "doc-1",
                "status": "success",
                "output_path": "/output/doc-1.html",
                "file_size": 2048,
                "render_time": 8.5
            },
            ...
        ]
    }
    """
    try:
        renderer = get_batch_renderer()
        result = renderer.get_batch_result(batch_id)
        
        if result is None:
            # Check if still processing
            status = renderer.get_batch_status(batch_id)
            if status == "processing":
                raise HTTPException(
                    status_code=202,
                    detail="Batch still processing"
                )
            raise HTTPException(
                status_code=404,
                detail=f"Batch {batch_id} not found"
            )
        
        return result.to_dict()
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting batch result: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Error getting batch result: {str(e)}"
        )


@router.get("/render-batch/{batch_id}/status")
async def get_batch_status(batch_id: str):
    """
    Get status of a batch rendering job
    
    Returns:
    {
        "batch_id": "uuid",
        "status": "pending|processing|completed|failed|cancelled",
        "timestamp": "2024-12-07T10:30:45"
    }
    """
    try:
        renderer = get_batch_renderer()
        status = renderer.get_batch_status(batch_id)
        
        if status is None:
            raise HTTPException(
                status_code=404,
                detail=f"Batch {batch_id} not found"
            )
        
        return {
            "batch_id": batch_id,
            "status": status,
            "timestamp": None  # TODO: Add timestamp
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting batch status: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Error getting batch status: {str(e)}"
        )


@router.delete("/render-batch/{batch_id}")
async def cancel_batch(batch_id: str):
    """
    Cancel or cleanup a batch rendering job
    
    Returns:
    {
        "batch_id": "uuid",
        "message": "Batch cancelled successfully"
    }
    """
    try:
        renderer = get_batch_renderer()
        
        # Try to cancel first
        cancelled = renderer.cancel_batch(batch_id)
        
        # Then cleanup
        cleaned = renderer.cleanup_batch(batch_id)
        
        if not cleaned:
            raise HTTPException(
                status_code=404,
                detail=f"Batch {batch_id} not found"
            )
        
        return {
            "batch_id": batch_id,
            "message": "Batch cancelled and cleaned up successfully"
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error cancelling batch: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Error cancelling batch: {str(e)}"
        )


@router.get("/render-batch/stats")
async def get_batch_stats():
    """
    Get overall statistics for batch rendering
    
    Returns:
    {
        "total_batches": 10,
        "completed_batches": 8,
        "processing_batches": 2,
        "total_documents": 50,
        "successful_documents": 48,
        "failed_documents": 2,
        "success_rate": 96.0
    }
    """
    try:
        renderer = get_batch_renderer()
        stats = renderer.get_stats()
        return stats
    
    except Exception as e:
        logger.error(f"Error getting batch stats: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Error getting batch stats: {str(e)}"
        )


@router.post("/render-batch/{batch_id}/stream")
async def stream_batch_progress(batch_id: str):
    """
    Stream progress updates for a batch (Server-Sent Events)
    
    Streams updates every second until batch completes
    """
    async def progress_generator():
        import asyncio
        import json
        
        renderer = get_batch_renderer()
        
        # Verify batch exists
        if renderer.get_batch_status(batch_id) is None:
            yield f"data: {json.dumps({'error': 'Batch not found'})}\n\n"
            return
        
        while True:
            # Get current progress
            progress = renderer.get_batch_progress(batch_id)
            status = renderer.get_batch_status(batch_id)
            
            if progress:
                data = {
                    **progress,
                    "status": status
                }
                yield f"data: {json.dumps(data)}\n\n"
            
            # Check if done
            if status != "processing":
                result = renderer.get_batch_result(batch_id)
                if result:
                    yield f"data: {json.dumps({'completed': True, 'status': result.status.value})}\n\n"
                break
            
            await asyncio.sleep(1)
    
    return StreamingResponse(
        progress_generator(),
        media_type="text/event-stream"
    )
