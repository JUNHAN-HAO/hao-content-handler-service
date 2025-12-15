"""HTML/Jinja2 renderer for rendering templates to HTML."""

from jinja2 import Template, TemplateError
from src.doc_handler.renderers.base import BaseRenderer, TemplateRenderError
from src.doc_handler.core.cache import get_template_cache
from typing import Dict, Any


class HtmlRenderer(BaseRenderer):
    """Renders Jinja2 templates to HTML format with caching."""

    def __init__(self, use_cache: bool = True):
        """Initialize HTML renderer.
        
        Args:
            use_cache: Whether to use template caching (default: True)
        """
        self.use_cache = use_cache
        self.cache = get_template_cache() if use_cache else None

    def render(self, template: str, data: Dict[str, Any]) -> bytes:
        """
        Render Jinja2 template to HTML.
        
        Args:
            template: Jinja2 template string
            data: Variables to substitute
            
        Returns:
            HTML content as UTF-8 encoded bytes
            
        Raises:
            TemplateRenderError: If template rendering fails
        """
        try:
            # Try to get compiled template from cache
            if self.use_cache:
                jinja_template = self.cache.get(template)
            else:
                jinja_template = None
            
            # If not in cache, compile it
            if jinja_template is None:
                jinja_template = Template(template)
                if self.use_cache:
                    self.cache.set(template, jinja_template)
            
            html = jinja_template.render(**data)
            return html.encode('utf-8')
        except TemplateError as e:
            raise TemplateRenderError(f"Template render error: {str(e)}")
        except Exception as e:
            raise TemplateRenderError(f"Unexpected error during rendering: {str(e)}")

    def get_content_type(self) -> str:
        """Get MIME type for HTML."""
        return "text/html; charset=utf-8"

    def get_extension(self) -> str:
        """Get file extension for HTML."""
        return "html"
