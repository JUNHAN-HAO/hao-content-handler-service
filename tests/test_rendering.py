"""Tests for multi-format document rendering."""

import pytest
import tempfile
from pathlib import Path
from io import BytesIO

from src.doc_handler.renderers.base import BaseRenderer, TemplateRenderError
from src.doc_handler.renderers.html_renderer import HtmlRenderer
from src.doc_handler.renderers.docx_renderer import DocxRenderer
from src.doc_handler.renderers.pdf_renderer import PdfRenderer
from src.doc_handler.renderers.factory import RendererFactory


class TestHtmlRenderer:
    """Test HTML rendering functionality."""

    def test_html_basic_rendering(self):
        """Test basic HTML rendering without template variables."""
        renderer = HtmlRenderer()
        template = "<p>Hello World</p>"
        result = renderer.render(template, {})
        
        assert isinstance(result, bytes)
        assert b"<p>Hello World</p>" in result
        assert result.startswith(b"<p>Hello World</p>")

    def test_html_with_template_variables(self):
        """Test HTML rendering with Jinja2 template variables."""
        renderer = HtmlRenderer()
        template = "<p>Hello {{name}}, you are {{age}} years old</p>"
        data = {"name": "Alice", "age": 30}
        result = renderer.render(template, data)
        
        assert isinstance(result, bytes)
        assert b"Hello Alice" in result
        assert b"30 years old" in result

    def test_html_content_type(self):
        """Test that HTML renderer returns correct content type."""
        renderer = HtmlRenderer()
        content_type = renderer.get_content_type()
        
        assert content_type == "text/html; charset=utf-8"

    def test_html_extension(self):
        """Test that HTML renderer returns correct file extension."""
        renderer = HtmlRenderer()
        extension = renderer.get_extension()
        
        assert extension == "html"

    def test_html_with_html_structure(self):
        """Test HTML rendering with full HTML structure."""
        renderer = HtmlRenderer()
        template = "<html><body><h1>{{title}}</h1><p>{{content}}</p></body></html>"
        data = {"title": "Test Title", "content": "Test Content"}
        result = renderer.render(template, data)
        
        assert b"<h1>Test Title</h1>" in result
        assert b"<p>Test Content</p>" in result


class TestDocxRenderer:
    """Test DOCX rendering functionality."""

    def test_docx_basic_rendering(self):
        """Test basic DOCX rendering."""
        renderer = DocxRenderer()
        template = "Hello World"
        result = renderer.render(template, {})
        
        assert isinstance(result, bytes)
        # DOCX files start with PK (zip magic bytes)
        assert result[:2] == b'PK'

    def test_docx_with_template_variables(self):
        """Test DOCX rendering with Jinja2 template variables."""
        renderer = DocxRenderer()
        template = "Hello {{name}}, welcome to {{company}}"
        data = {"name": "Bob", "company": "TechCorp"}
        result = renderer.render(template, data)
        
        assert isinstance(result, bytes)
        assert result[:2] == b'PK'

    def test_docx_with_markdown_heading(self):
        """Test DOCX rendering with markdown-style heading."""
        renderer = DocxRenderer()
        template = "# Main Title\nSome content here"
        result = renderer.render(template, {})
        
        assert isinstance(result, bytes)
        assert result[:2] == b'PK'

    def test_docx_with_markdown_bullets(self):
        """Test DOCX rendering with markdown-style bullets."""
        renderer = DocxRenderer()
        template = "# Shopping List\n- Milk\n- Eggs\n- Bread"
        result = renderer.render(template, {})
        
        assert isinstance(result, bytes)
        assert result[:2] == b'PK'

    def test_docx_content_type(self):
        """Test that DOCX renderer returns correct content type."""
        renderer = DocxRenderer()
        content_type = renderer.get_content_type()
        
        assert content_type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

    def test_docx_extension(self):
        """Test that DOCX renderer returns correct file extension."""
        renderer = DocxRenderer()
        extension = renderer.get_extension()
        
        assert extension == "docx"


class TestPdfRenderer:
    """Test PDF rendering functionality."""

    def test_pdf_basic_rendering(self):
        """Test basic PDF rendering."""
        renderer = PdfRenderer()
        template = "<p>Hello World</p>"
        result = renderer.render(template, {})
        
        assert isinstance(result, bytes)
        # PDF files start with %PDF magic bytes
        assert result.startswith(b'%PDF')

    def test_pdf_with_template_variables(self):
        """Test PDF rendering with Jinja2 template variables."""
        renderer = PdfRenderer()
        template = "<h1>{{title}}</h1><p>Author: {{author}}</p>"
        data = {"title": "Report 2025", "author": "Charlie"}
        result = renderer.render(template, data)
        
        assert isinstance(result, bytes)
        assert result.startswith(b'%PDF')

    def test_pdf_with_complex_html(self):
        """Test PDF rendering with complex HTML structure."""
        renderer = PdfRenderer()
        template = """
        <h1>Title</h1>
        <p>This is a paragraph.</p>
        <ul>
            <li>Item 1</li>
            <li>Item 2</li>
        </ul>
        <table>
            <tr><td>Cell 1</td><td>Cell 2</td></tr>
        </table>
        """
        result = renderer.render(template, {})
        
        assert isinstance(result, bytes)
        assert result.startswith(b'%PDF')

    def test_pdf_content_type(self):
        """Test that PDF renderer returns correct content type."""
        renderer = PdfRenderer()
        content_type = renderer.get_content_type()
        
        assert content_type == "application/pdf"

    def test_pdf_extension(self):
        """Test that PDF renderer returns correct file extension."""
        renderer = PdfRenderer()
        extension = renderer.get_extension()
        
        assert extension == "pdf"


class TestRendererFactory:
    """Test RendererFactory functionality."""

    def test_factory_get_html_renderer(self):
        """Test that factory returns HtmlRenderer for 'html' format."""
        renderer = RendererFactory.get_renderer("html")
        
        assert isinstance(renderer, HtmlRenderer)

    def test_factory_get_docx_renderer(self):
        """Test that factory returns DocxRenderer for 'docx' format."""
        renderer = RendererFactory.get_renderer("docx")
        
        assert isinstance(renderer, DocxRenderer)

    def test_factory_get_pdf_renderer(self):
        """Test that factory returns PdfRenderer for 'pdf' format."""
        renderer = RendererFactory.get_renderer("pdf")
        
        assert isinstance(renderer, PdfRenderer)

    def test_factory_unsupported_format(self):
        """Test that factory raises ValueError for unsupported format."""
        with pytest.raises(ValueError) as exc_info:
            RendererFactory.get_renderer("pptx")
        
        assert "Unsupported format" in str(exc_info.value)
        assert "pptx" in str(exc_info.value)

    def test_factory_supported_formats(self):
        """Test that factory returns correct list of supported formats."""
        formats = RendererFactory.get_supported_formats()
        
        assert isinstance(formats, list)
        assert "html" in formats
        assert "docx" in formats
        assert "pdf" in formats
        assert len(formats) == 3

    def test_factory_case_insensitive(self):
        """Test that factory format matching is case-insensitive."""
        # Should not raise ValueError
        renderer = RendererFactory.get_renderer("HTML")
        assert isinstance(renderer, HtmlRenderer)
        
        renderer = RendererFactory.get_renderer("DoCx")
        assert isinstance(renderer, DocxRenderer)

    def test_factory_with_whitespace(self):
        """Test that factory doesn't trim whitespace from format."""
        with pytest.raises(ValueError):
            RendererFactory.get_renderer(" html ")


class TestRendererBase:
    """Test BaseRenderer abstract class."""

    def test_base_renderer_cannot_instantiate(self):
        """Test that BaseRenderer cannot be instantiated directly."""
        with pytest.raises(TypeError):
            BaseRenderer()

    def test_template_render_error(self):
        """Test TemplateRenderError exception."""
        error = TemplateRenderError("Test error message")
        
        assert isinstance(error, Exception)
        assert str(error) == "Test error message"


class TestRendererIntegration:
    """Integration tests for all renderers working together."""

    def test_all_renderers_implement_interface(self):
        """Test that all renderers implement the BaseRenderer interface."""
        renderers = [
            RendererFactory.get_renderer("html"),
            RendererFactory.get_renderer("docx"),
            RendererFactory.get_renderer("pdf"),
        ]
        
        for renderer in renderers:
            assert hasattr(renderer, 'render')
            assert callable(renderer.render)
            assert hasattr(renderer, 'get_content_type')
            assert callable(renderer.get_content_type)
            assert hasattr(renderer, 'get_extension')
            assert callable(renderer.get_extension)

    def test_same_template_different_formats(self):
        """Test rendering same template in different formats."""
        template = "Test Document: {{title}}"
        data = {"title": "2025 Report"}
        
        html_result = RendererFactory.get_renderer("html").render(template, data)
        docx_result = RendererFactory.get_renderer("docx").render(template, data)
        pdf_result = RendererFactory.get_renderer("pdf").render(template, data)
        
        # All should return bytes
        assert isinstance(html_result, bytes)
        assert isinstance(docx_result, bytes)
        assert isinstance(pdf_result, bytes)
        
        # Different formats should have different magic bytes
        assert html_result.startswith(b'Test') or html_result.startswith(b'<')
        assert docx_result[:2] == b'PK'
        assert pdf_result.startswith(b'%PDF')

    def test_empty_template_all_formats(self):
        """Test rendering empty template in all formats."""
        template = ""
        
        html_result = RendererFactory.get_renderer("html").render(template, {})
        docx_result = RendererFactory.get_renderer("docx").render(template, {})
        pdf_result = RendererFactory.get_renderer("pdf").render(template, {})
        
        assert isinstance(html_result, bytes)
        assert isinstance(docx_result, bytes)
        assert isinstance(pdf_result, bytes)

    def test_complex_template_variables_all_formats(self):
        """Test complex template variables in all formats."""
        template = """
        Name: {{name}}
        Email: {{email}}
        Active: {{active}}
        """
        data = {
            "name": "John Doe",
            "email": "john@example.com",
            "active": True,
        }
        
        html_result = RendererFactory.get_renderer("html").render(template, data)
        docx_result = RendererFactory.get_renderer("docx").render(template, data)
        pdf_result = RendererFactory.get_renderer("pdf").render(template, data)
        
        assert isinstance(html_result, bytes)
        assert isinstance(docx_result, bytes)
        assert isinstance(pdf_result, bytes)
