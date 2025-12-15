"""Renderer factory for creating appropriate renderer instances."""

from src.doc_handler.renderers.base import BaseRenderer
from src.doc_handler.renderers.html_renderer import HtmlRenderer
from src.doc_handler.renderers.docx_renderer import DocxRenderer
from src.doc_handler.renderers.pdf_renderer import PdfRenderer
from typing import Dict, Type


class RendererFactory:
    """Factory for creating document renderers based on format."""

    _renderers: Dict[str, Type[BaseRenderer]] = {
        "html": HtmlRenderer,
        "docx": DocxRenderer,
        "pdf": PdfRenderer,
    }
    
    # Global caching flag
    _use_cache = True

    @classmethod
    def set_cache_enabled(cls, enabled: bool) -> None:
        """Enable or disable caching for all renderers.
        
        Args:
            enabled: True to enable caching, False to disable
        """
        cls._use_cache = enabled

    @classmethod
    def get_renderer(cls, format: str, use_cache: bool = None) -> BaseRenderer:
        """
        Get a renderer instance for the specified format.
        
        Args:
            format: Document format ('html', 'docx', or 'pdf')
            use_cache: Override global caching setting (default: uses global setting)
            
        Returns:
            Renderer instance
            
        Raises:
            ValueError: If format is not supported
        """
        format_lower = format.lower()
        renderer_class = cls._renderers.get(format_lower)
        
        if not renderer_class:
            supported = ", ".join(cls._renderers.keys())
            raise ValueError(
                f"Unsupported format: {format}. Supported formats: {supported}"
            )
        
        # Use provided cache flag or global setting
        cache_enabled = use_cache if use_cache is not None else cls._use_cache
        
        # HtmlRenderer has caching support
        if format_lower == "html":
            return renderer_class(use_cache=cache_enabled)
        else:
            # Other renderers don't have cache parameter yet
            return renderer_class()

    @classmethod
    def get_supported_formats(cls) -> list:
        """
        Get list of supported formats.
        
        Returns:
            List of supported format strings
        """
        return list(cls._renderers.keys())
