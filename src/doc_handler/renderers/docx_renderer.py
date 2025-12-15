"""DOCX renderer for rendering templates to Word documents."""

from io import BytesIO
from jinja2 import Template
from docx import Document
from docx.shared import Pt, RGBColor, Inches
from src.doc_handler.renderers.base import BaseRenderer, TemplateRenderError
from typing import Dict, Any


class DocxRenderer(BaseRenderer):
    """Renders Jinja2 templates to DOCX (Word) format."""

    def render(self, template: str, data: Dict[str, Any]) -> bytes:
        """
        Render Jinja2 template to DOCX format.
        
        Args:
            template: Jinja2 template string (can contain HTML-like markup)
            data: Variables to substitute
            
        Returns:
            DOCX content as bytes
            
        Raises:
            TemplateRenderError: If rendering fails
        """
        try:
            # Step 1: Render Jinja2 template
            jinja_template = Template(template)
            rendered_text = jinja_template.render(**data)
            
            # Step 2: Create DOCX document
            doc = Document()
            
            # Step 3: Add rendered content as paragraphs
            # Split by lines and add each non-empty line as a paragraph
            for line in rendered_text.split('\n'):
                line = line.strip()
                if line:
                    # Try to parse simple markdown-like syntax
                    if line.startswith('# '):
                        # Heading 1
                        p = doc.add_heading(line[2:], level=1)
                    elif line.startswith('## '):
                        # Heading 2
                        p = doc.add_heading(line[3:], level=2)
                    elif line.startswith('### '):
                        # Heading 3
                        p = doc.add_heading(line[4:], level=3)
                    elif line.startswith('- '):
                        # Bullet point
                        p = doc.add_paragraph(line[2:], style='List Bullet')
                    else:
                        # Regular paragraph
                        doc.add_paragraph(line)
            
            # Step 4: Convert to bytes
            output = BytesIO()
            doc.save(output)
            output.seek(0)
            return output.read()
            
        except Exception as e:
            raise TemplateRenderError(f"DOCX render error: {str(e)}")

    def get_content_type(self) -> str:
        """Get MIME type for DOCX."""
        return "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

    def get_extension(self) -> str:
        """Get file extension for DOCX."""
        return "docx"
