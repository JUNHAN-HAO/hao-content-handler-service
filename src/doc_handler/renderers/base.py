"""Base renderer interface for document formats."""

from abc import ABC, abstractmethod
from typing import Dict, Any


class BaseRenderer(ABC):
    """Abstract base class for document renderers."""

    @abstractmethod
    def render(self, template: str, data: Dict[str, Any]) -> bytes:
        """
        Render template with data to specific format.
        
        Args:
            template: Template string (can be HTML, markdown, etc.)
            data: Dictionary of variables to substitute in template
            
        Returns:
            Rendered document as bytes
            
        Raises:
            TemplateRenderError: If rendering fails
        """
        pass

    @abstractmethod
    def get_content_type(self) -> str:
        """
        Get MIME type for rendered content.
        
        Returns:
            MIME type string (e.g., 'text/html', 'application/pdf')
        """
        pass

    @abstractmethod
    def get_extension(self) -> str:
        """
        Get file extension for rendered content.
        
        Returns:
            File extension without dot (e.g., 'html', 'pdf', 'docx')
        """
        pass


class TemplateRenderError(Exception):
    """Raised when template rendering fails."""
    pass
