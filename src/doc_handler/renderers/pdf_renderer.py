"""PDF renderer for rendering templates to PDF documents."""

import os
import logging
from io import BytesIO
from jinja2 import Template
from weasyprint import HTML, CSS
from src.doc_handler.renderers.base import BaseRenderer, TemplateRenderError
from src.doc_handler.core.font_cache import FontCache
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)


class PdfRenderer(BaseRenderer):
    """Renders Jinja2 templates to PDF format using WeasyPrint.
    
    Features:
    - Jinja2 template rendering
    - Font caching for improved performance
    - Configurable CSS styling
    - Automatic HTML structure generation
    """
    
    # Class-level font cache (shared across instances)
    _font_cache: Optional[FontCache] = None
    _font_cache_enabled = True

    # Default CSS for PDF styling
    DEFAULT_CSS = """
    <style>
        body {
            font-family: Arial, sans-serif;
            font-size: 12pt;
            line-height: 1.5;
            margin: 2cm;
            color: #333;
        }
        h1 {
            font-size: 24pt;
            font-weight: bold;
            margin: 0.5cm 0;
            color: #000;
        }
        h2 {
            font-size: 18pt;
            font-weight: bold;
            margin: 0.4cm 0;
            color: #000;
        }
        h3 {
            font-size: 14pt;
            font-weight: bold;
            margin: 0.3cm 0;
            color: #000;
        }
        p {
            margin: 0.2cm 0;
        }
        ul, ol {
            margin: 0.2cm 0;
            padding-left: 1cm;
        }
        li {
            margin: 0.1cm 0;
        }
        table {
            border-collapse: collapse;
            width: 100%;
            margin: 0.3cm 0;
        }
        th, td {
            border: 1px solid #999;
            padding: 0.2cm;
            text-align: left;
        }
        th {
            background-color: #f0f0f0;
            font-weight: bold;
        }
        code {
            font-family: 'Courier New', monospace;
            background-color: #f5f5f5;
            padding: 0.1cm 0.2cm;
        }
        pre {
            background-color: #f5f5f5;
            padding: 0.3cm;
            overflow-x: auto;
        }
    </style>
    """

    @classmethod
    def initialize_font_cache(cls, enable_preload: bool = True, font_dirs: Optional[list] = None) -> None:
        """Initialize the shared font cache.
        
        Args:
            enable_preload: Whether to preload fonts on initialization
            font_dirs: Custom font directories to scan
        """
        if cls._font_cache is None:
            logger.info("Initializing PDF renderer font cache...")
            cls._font_cache = FontCache(enable_preload=enable_preload, font_dirs=font_dirs)
            stats = cls._font_cache.get_stats()
            logger.info(f"Font cache ready: {stats.total_fonts} fonts loaded")
    
    @classmethod
    def enable_font_cache(cls) -> None:
        """Enable font caching for PDF rendering."""
        if cls._font_cache:
            cls._font_cache.enable()
        cls._font_cache_enabled = True
        logger.info("PDF font cache enabled")
    
    @classmethod
    def disable_font_cache(cls) -> None:
        """Disable font caching for PDF rendering."""
        if cls._font_cache:
            cls._font_cache.disable()
        cls._font_cache_enabled = False
        logger.info("PDF font cache disabled")
    
    @classmethod
    def get_font_cache_stats(cls) -> dict:
        """Get font cache statistics.
        
        Returns:
            Dictionary with cache statistics
        """
        if cls._font_cache is None:
            return {}
        
        stats = cls._font_cache.get_stats()
        return {
            'total_fonts': stats.total_fonts,
            'loaded_fonts': stats.loaded_fonts,
            'failed_fonts': stats.failed_fonts,
            'total_lookups': stats.total_lookups,
            'cache_hits': stats.cache_hits,
            'cache_misses': stats.cache_misses,
            'hit_ratio': stats.hit_percentage,
            'enabled': cls._font_cache.is_enabled(),
        }

    def render(self, template: str, data: Dict[str, Any]) -> bytes:
        """
        Render Jinja2 template to PDF format.
        
        Args:
            template: Jinja2 template string (preferably HTML)
            data: Variables to substitute
            
        Returns:
            PDF content as bytes
            
        Raises:
            TemplateRenderError: If rendering fails
        """
        try:
            # Step 1: Render Jinja2 template
            jinja_template = Template(template)
            html_content = jinja_template.render(**data)
            
            # Step 2: Wrap with CSS and complete HTML structure
            full_html = f"""
            <!DOCTYPE html>
            <html>
            <head>
                <meta charset="UTF-8">
                {self.DEFAULT_CSS}
            </head>
            <body>
                {html_content}
            </body>
            </html>
            """
            
            # Step 3: Convert HTML to PDF using WeasyPrint
            html = HTML(string=full_html)
            pdf_bytes = html.write_pdf()
            return pdf_bytes
            
        except Exception as e:
            raise TemplateRenderError(f"PDF render error: {str(e)}")

    def get_content_type(self) -> str:
        """Get MIME type for PDF."""
        return "application/pdf"

    def get_extension(self) -> str:
        """Get file extension for PDF."""
        return "pdf"
