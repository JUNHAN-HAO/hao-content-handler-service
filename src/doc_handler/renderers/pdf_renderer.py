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
            # Step 1: Render Jinja2 template with proper encoding
            jinja_template = Template(template, autoescape=False)
            html_content = jinja_template.render(**data)

            # Ensure the content is properly encoded as UTF-8
            if isinstance(html_content, str):
                # Force UTF-8 encoding and decoding to handle any encoding issues
                html_content = html_content.encode('utf-8').decode('utf-8')

            # Step 2: Check if HTML already has <html> and <head> tags
            html_content_lower = html_content.strip().lower()
            has_html_tag = html_content_lower.startswith('<html')
            has_head_tag = '<head' in html_content_lower

            if has_html_tag and has_head_tag:
                # Template already has complete HTML structure
                # Just ensure charset is set for PDF compatibility
                if '<meta charset' not in html_content_lower:
                    # Add charset meta tag if missing
                    html_content = html_content.replace('<head>', '<head>\n    <meta charset="UTF-8">\n    <meta http-equiv="Content-Type" content="text/html; charset=UTF-8">', 1)
                full_html = html_content
            else:
                # Template needs complete HTML structure
                # Use enhanced CSS with better Chinese font support
                enhanced_css = """
    <style>
        /* Chinese font support */
        @font-face {
            font-family: 'Noto Sans CJK SC';
            src: local('Noto Sans CJK SC Regular');
        }
        @font-face {
            font-family: 'Microsoft YaHei';
            src: local('Microsoft YaHei');
        }
        @font-face {
            font-family: 'SimSun';
            src: local('SimSun');
        }
        @font-face {
            font-family: 'Arial Unicode MS';
            src: local('Arial Unicode MS');
        }
        @font-face {
            font-family: 'PingFang SC';
            src: local('PingFang SC Regular');
        }

        * {
            box-sizing: border-box;
        }

        body {
            font-family: 'Microsoft YaHei', 'PingFang SC', 'Noto Sans CJK SC', 'SimSun', 'Arial Unicode MS', 'DejaVu Sans', Arial, sans-serif;
            font-size: 12pt;
            line-height: 1.6;
            margin: 2cm;
            color: #000;
            -webkit-font-smoothing: antialiased;
            text-rendering: optimizeLegibility;
        }

        h1, h2, h3, h4, h5, h6 {
            font-weight: bold;
            color: #000;
            margin: 0.5em 0;
            line-height: 1.2;
        }

        h1 { font-size: 24pt; }
        h2 { font-size: 18pt; }
        h3 { font-size: 14pt; }
        h4 { font-size: 12pt; }

        p {
            margin: 0.3em 0;
            color: #000;
            orphans: 3;
            widows: 3;
        }

        table {
            border-collapse: collapse;
            width: 100%;
            margin: 0.5em 0;
            font-size: 10pt;
        }

        th, td {
            border: 1px solid #666;
            padding: 0.3em;
            text-align: left;
            color: #000;
            vertical-align: top;
        }

        th {
            background-color: #f5f5f5;
            font-weight: bold;
            color: #000;
        }

        /* Ensure all text elements support Chinese */
        div, span, strong, b, em, i, u {
            color: #000;
        }

        /* Code and pre elements */
        code, pre {
            font-family: 'Courier New', 'DejaVu Sans Mono', monospace;
            background-color: #f8f8f8;
            color: #000;
        }

        pre {
            white-space: pre-wrap;
            margin: 0.5em 0;
            padding: 0.5em;
            border: 1px solid #ddd;
            overflow-x: auto;
        }
    </style>
    """

                full_html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta http-equiv="Content-Type" content="text/html; charset=UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Document</title>
    {enhanced_css}
</head>
<body>
    {html_content}
</body>
</html>"""

            # Step 3: Convert HTML to PDF using WeasyPrint with enhanced settings
            try:
                # Create HTML object with explicit UTF-8 encoding and additional options
                from weasyprint.text.fonts import FontConfiguration
                font_config = FontConfiguration()

                # Create HTML object with font configuration
                html = HTML(string=full_html, encoding='utf-8')
                pdf_bytes = html.write_pdf(font_config=font_config)

                return pdf_bytes

            except Exception as pdf_error:
                logger.warning(f"PDF generation failed with enhanced HTML: {pdf_error}")

                # If enhanced PDF generation fails, try with minimal approach
                try:
                    minimal_html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta http-equiv="Content-Type" content="text/html; charset=UTF-8">
    <title>Document</title>
    <style>
        body {{
            font-family: 'DejaVu Sans', 'Arial Unicode MS', Arial, sans-serif;
            font-size: 12pt;
            line-height: 1.5;
            margin: 2cm;
            color: #000;
        }}
        * {{ color: #000; }}
    </style>
</head>
<body>
    <div style="font-family: 'DejaVu Sans', monospace; white-space: pre-wrap;">
        {html_content}
    </div>
</body>
</html>"""

                    html = HTML(string=minimal_html, encoding='utf-8')
                    pdf_bytes = html.write_pdf()
                    return pdf_bytes

                except Exception as minimal_error:
                    logger.error(f"Minimal PDF generation also failed: {minimal_error}")
                    raise TemplateRenderError(f"PDF render error: Both enhanced and minimal approaches failed. Enhanced: {pdf_error}, Minimal: {minimal_error}")

        except Exception as e:
            raise TemplateRenderError(f"PDF render error: {str(e)}")

    def get_content_type(self) -> str:
        """Get MIME type for PDF."""
        return "application/pdf"

    def get_extension(self) -> str:
        """Get file extension for PDF."""
        return "pdf"
