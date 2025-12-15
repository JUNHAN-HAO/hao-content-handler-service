"""
Comprehensive test suite for enhanced DOCX features

Tests cover:
- Table creation and formatting
- Image embedding
- Text styling
- Headers and footers
- List creation
- Paragraph styling
- Document properties
- Byte output
"""

import pytest
import tempfile
from pathlib import Path
from io import BytesIO

from src.doc_handler.renderers.docx_renderer_enhanced import (
    EnhancedDocxRenderer,
    TextStyle,
    TableStyle,
    ParagraphStyle,
    create_enhanced_renderer,
)


class TestEnhancedDocxRenderer:
    """Basic renderer initialization and setup tests"""
    
    def test_renderer_initialization(self):
        """Test renderer can be instantiated"""
        renderer = EnhancedDocxRenderer()
        assert renderer is not None
        assert renderer.document is None
    
    def test_create_document(self):
        """Test document creation"""
        renderer = EnhancedDocxRenderer()
        doc = renderer.create_document()
        assert doc is not None
        assert renderer.document is not None
    
    def test_factory_function(self):
        """Test factory function"""
        renderer = create_enhanced_renderer()
        assert isinstance(renderer, EnhancedDocxRenderer)
        doc = renderer.create_document()
        assert doc is not None


class TestParagraphOperations:
    """Tests for paragraph creation and styling"""
    
    def test_add_simple_paragraph(self):
        """Test adding a simple paragraph"""
        renderer = EnhancedDocxRenderer()
        renderer.create_document()
        para = renderer.add_paragraph("Test paragraph")
        assert para is not None
    
    def test_add_paragraph_without_document(self):
        """Test adding paragraph without creating document first"""
        renderer = EnhancedDocxRenderer()
        with pytest.raises(ValueError):
            renderer.add_paragraph("Test")
    
    def test_add_heading(self):
        """Test adding headings"""
        renderer = EnhancedDocxRenderer()
        renderer.create_document()
        heading = renderer.add_heading("Test Heading", level=1)
        assert heading is not None
    
    def test_paragraph_with_text_style(self):
        """Test paragraph with text styling"""
        renderer = EnhancedDocxRenderer()
        renderer.create_document()
        
        style = TextStyle(bold=True, italic=True)
        para = renderer.add_paragraph("Styled text", text_style=style)
        assert para is not None
    
    def test_paragraph_with_paragraph_style(self):
        """Test paragraph with paragraph styling"""
        renderer = EnhancedDocxRenderer()
        renderer.create_document()
        
        style = ParagraphStyle(alignment='center', spacing_after=12)
        para = renderer.add_paragraph("Centered paragraph", style=style)
        assert para is not None
    
    def test_text_style_color(self):
        """Test text color styling"""
        renderer = EnhancedDocxRenderer()
        renderer.create_document()
        
        style = TextStyle(color="#FF0000")  # Red
        para = renderer.add_paragraph("Red text", text_style=style)
        assert para is not None
    
    def test_text_style_font_size(self):
        """Test font size styling"""
        renderer = EnhancedDocxRenderer()
        renderer.create_document()
        
        style = TextStyle(font_size=16)
        para = renderer.add_paragraph("Larger text", text_style=style)
        assert para is not None
    
    def test_text_style_font_name(self):
        """Test font name styling"""
        renderer = EnhancedDocxRenderer()
        renderer.create_document()
        
        style = TextStyle(font_name='Arial')
        para = renderer.add_paragraph("Arial text", text_style=style)
        assert para is not None


class TestTableOperations:
    """Tests for table creation and formatting"""
    
    def test_create_simple_table(self):
        """Test creating a simple table"""
        renderer = EnhancedDocxRenderer()
        renderer.create_document()
        
        table = renderer.add_table(3, 3)
        assert table is not None
        assert len(table.rows) == 3
        assert len(table.rows[0].cells) == 3
    
    def test_table_with_headers(self):
        """Test creating table with headers"""
        renderer = EnhancedDocxRenderer()
        renderer.create_document()
        
        headers = ["Name", "Age", "City"]
        table = renderer.add_table(2, 3, headers=headers)
        assert table is not None
        assert len(table.rows) == 3  # Header + 2 data rows
    
    def test_table_with_data(self):
        """Test creating table with data"""
        renderer = EnhancedDocxRenderer()
        renderer.create_document()
        
        headers = ["Name", "Age"]
        data = [
            ["Alice", "30"],
            ["Bob", "25"],
        ]
        table = renderer.add_table(2, 2, headers=headers, data=data)
        assert table is not None
        assert len(table.rows) == 3
    
    def test_table_with_styling(self):
        """Test table with styling"""
        renderer = EnhancedDocxRenderer()
        renderer.create_document()
        
        style = TableStyle(
            width_percent=80,
            header_bg_color="CCCCCC",
            border_size=2
        )
        table = renderer.add_table(2, 2, style_config=style)
        assert table is not None
    
    def test_table_alignment(self):
        """Test table alignment options"""
        renderer = EnhancedDocxRenderer()
        renderer.create_document()
        
        headers = ["Col 1", "Col 2", "Col 3"]
        data = [["A", "B", "C"]]
        table = renderer.add_table(1, 3, headers=headers, data=data)
        assert table is not None
    
    def test_large_table(self):
        """Test creating larger tables"""
        renderer = EnhancedDocxRenderer()
        renderer.create_document()
        
        table = renderer.add_table(10, 5)
        assert table is not None
        assert len(table.rows) == 10
    
    def test_table_without_document(self):
        """Test table creation without document"""
        renderer = EnhancedDocxRenderer()
        with pytest.raises(ValueError):
            renderer.add_table(2, 2)


class TestListOperations:
    """Tests for list creation"""
    
    def test_unordered_list(self):
        """Test creating unordered list"""
        renderer = EnhancedDocxRenderer()
        renderer.create_document()
        
        items = ["First item", "Second item", "Third item"]
        paragraphs = renderer.add_list(items, ordered=False)
        assert len(paragraphs) == 3
    
    def test_ordered_list(self):
        """Test creating ordered list"""
        renderer = EnhancedDocxRenderer()
        renderer.create_document()
        
        items = ["First item", "Second item", "Third item"]
        paragraphs = renderer.add_list(items, ordered=True)
        assert len(paragraphs) == 3
    
    def test_nested_list(self):
        """Test creating nested list"""
        renderer = EnhancedDocxRenderer()
        renderer.create_document()
        
        items = ["Item 1", "Item 2"]
        paragraphs = renderer.add_list(items, level=1)
        assert len(paragraphs) == 2
    
    def test_empty_list(self):
        """Test creating empty list"""
        renderer = EnhancedDocxRenderer()
        renderer.create_document()
        
        paragraphs = renderer.add_list([])
        assert len(paragraphs) == 0
    
    def test_list_without_document(self):
        """Test list creation without document"""
        renderer = EnhancedDocxRenderer()
        with pytest.raises(ValueError):
            renderer.add_list(["Item"])


class TestImageOperations:
    """Tests for image handling"""
    
    def test_add_image_with_path(self):
        """Test adding image from file"""
        renderer = EnhancedDocxRenderer()
        renderer.create_document()
        
        # Create temporary image file
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
            # Simple PNG header (minimal valid file)
            png_header = b'\x89PNG\r\n\x1a\n'
            f.write(png_header)
            f.write(b'\x00' * 100)  # Padding
            temp_path = f.name
        
        try:
            para = renderer.add_image(temp_path)
            assert para is not None
        finally:
            Path(temp_path).unlink()
    
    def test_add_image_with_width(self):
        """Test adding image with width constraint"""
        renderer = EnhancedDocxRenderer()
        renderer.create_document()
        
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
            png_header = b'\x89PNG\r\n\x1a\n'
            f.write(png_header)
            f.write(b'\x00' * 100)
            temp_path = f.name
        
        try:
            para = renderer.add_image(temp_path, width=3.0)
            assert para is not None
        finally:
            Path(temp_path).unlink()
    
    def test_add_image_with_caption(self):
        """Test adding image with caption"""
        renderer = EnhancedDocxRenderer()
        renderer.create_document()
        
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
            png_header = b'\x89PNG\r\n\x1a\n'
            f.write(png_header)
            f.write(b'\x00' * 100)
            temp_path = f.name
        
        try:
            para = renderer.add_image(temp_path, caption="Test Image")
            assert para is not None
        finally:
            Path(temp_path).unlink()
    
    def test_image_not_found(self):
        """Test handling missing image file"""
        renderer = EnhancedDocxRenderer()
        renderer.create_document()
        
        result = renderer.add_image("/nonexistent/image.png")
        assert result is None
    
    def test_image_without_document(self):
        """Test image addition without document"""
        renderer = EnhancedDocxRenderer()
        with pytest.raises(ValueError):
            renderer.add_image("test.png")


class TestHeaderFooterOperations:
    """Tests for header and footer functionality"""
    
    def test_add_header(self):
        """Test adding header"""
        renderer = EnhancedDocxRenderer()
        renderer.create_document()
        
        header = renderer.add_header("Document Header")
        assert header is not None
    
    def test_add_footer(self):
        """Test adding footer"""
        renderer = EnhancedDocxRenderer()
        renderer.create_document()
        
        footer = renderer.add_footer("Document Footer")
        assert footer is not None
    
    def test_header_and_footer_together(self):
        """Test adding header and footer together"""
        renderer = EnhancedDocxRenderer()
        renderer.create_document()
        
        header = renderer.add_header("Header Text")
        footer = renderer.add_footer("Footer Text")
        assert header is not None
        assert footer is not None
    
    def test_header_without_document(self):
        """Test header without document"""
        renderer = EnhancedDocxRenderer()
        with pytest.raises(ValueError):
            renderer.add_header("Header")


class TestSectionOperations:
    """Tests for section/page break operations"""
    
    def test_add_section_break(self):
        """Test adding section break"""
        renderer = EnhancedDocxRenderer()
        renderer.create_document()
        
        renderer.add_paragraph("Page 1")
        renderer.add_section_break()
        renderer.add_paragraph("Page 2")
    
    def test_multiple_section_breaks(self):
        """Test adding multiple section breaks"""
        renderer = EnhancedDocxRenderer()
        renderer.create_document()
        
        for i in range(3):
            renderer.add_paragraph(f"Page {i+1}")
            if i < 2:
                renderer.add_section_break()


class TestDocumentProperties:
    """Tests for document metadata"""
    
    def test_set_document_properties(self):
        """Test setting document properties"""
        renderer = EnhancedDocxRenderer()
        renderer.create_document()
        
        renderer.set_document_properties(
            title="Test Document",
            author="Test Author",
            subject="Test Subject",
            keywords="test, document"
        )
        
        props = renderer.document.core_properties
        assert props.title == "Test Document"
        assert props.author == "Test Author"
    
    def test_document_properties_partial(self):
        """Test setting partial document properties"""
        renderer = EnhancedDocxRenderer()
        renderer.create_document()
        
        renderer.set_document_properties(title="Only Title")
        assert renderer.document.core_properties.title == "Only Title"


class TestDocumentSerialization:
    """Tests for saving documents"""
    
    def test_save_to_file(self):
        """Test saving document to file"""
        renderer = EnhancedDocxRenderer()
        renderer.create_document()
        renderer.add_paragraph("Test content")
        
        with tempfile.NamedTemporaryFile(suffix='.docx', delete=False) as f:
            temp_path = f.name
        
        try:
            result = renderer.save(temp_path)
            assert result is True
            assert Path(temp_path).exists()
            assert Path(temp_path).stat().st_size > 0
        finally:
            Path(temp_path).unlink()
    
    def test_save_to_bytes(self):
        """Test saving document to bytes"""
        renderer = EnhancedDocxRenderer()
        renderer.create_document()
        renderer.add_paragraph("Test content")
        
        byte_content = renderer.save_to_bytes()
        assert isinstance(byte_content, bytes)
        assert len(byte_content) > 0
        # Check for DOCX signature (PK zip format)
        assert byte_content[:2] == b'PK'
    
    def test_save_without_document(self):
        """Test saving without document"""
        renderer = EnhancedDocxRenderer()
        with pytest.raises(ValueError):
            renderer.save("test.docx")


class TestComplexDocuments:
    """Integration tests for complex document creation"""
    
    def test_document_with_all_features(self):
        """Test creating document with all features"""
        renderer = EnhancedDocxRenderer()
        renderer.create_document()
        
        # Header
        renderer.add_header("Test Report")
        
        # Footer
        renderer.add_footer("Page 1")
        
        # Document properties
        renderer.set_document_properties(
            title="Complete Test",
            author="Test Suite"
        )
        
        # Headings
        renderer.add_heading("Main Title", level=1)
        renderer.add_heading("Subtitle", level=2)
        
        # Paragraphs with styling
        style = TextStyle(bold=True, color="#0000FF")
        renderer.add_paragraph("Bold blue text", text_style=style)
        
        # Table
        headers = ["Column 1", "Column 2", "Column 3"]
        data = [
            ["Data 1", "Data 2", "Data 3"],
            ["Data 4", "Data 5", "Data 6"],
        ]
        renderer.add_table(2, 3, headers=headers, data=data)
        
        # List
        renderer.add_list(["Item 1", "Item 2", "Item 3"])
        
        # Save and verify
        with tempfile.NamedTemporaryFile(suffix='.docx', delete=False) as f:
            temp_path = f.name
        
        try:
            result = renderer.save(temp_path)
            assert result is True
            assert Path(temp_path).exists()
        finally:
            Path(temp_path).unlink()
    
    def test_multi_page_document(self):
        """Test creating multi-page document"""
        renderer = EnhancedDocxRenderer()
        renderer.create_document()
        
        for page_num in range(3):
            renderer.add_heading(f"Page {page_num + 1}", level=1)
            renderer.add_paragraph(f"Content for page {page_num + 1}")
            
            if page_num < 2:
                renderer.add_section_break()
        
        bytes_content = renderer.save_to_bytes()
        assert len(bytes_content) > 0
    
    def test_professional_report_structure(self):
        """Test creating professional report structure"""
        renderer = EnhancedDocxRenderer()
        renderer.create_document()
        
        # Cover
        renderer.set_document_properties(
            title="Professional Report",
            author="Report Generator"
        )
        
        # Header and footer
        renderer.add_header("Professional Report")
        renderer.add_footer("Confidential")
        
        # Title page
        renderer.add_heading("Professional Report", level=1)
        renderer.add_paragraph("Prepared by: Test System")
        renderer.add_section_break()
        
        # Table of contents style section
        renderer.add_heading("Contents", level=2)
        renderer.add_list([
            "Introduction",
            "Methodology",
            "Results",
            "Conclusion"
        ])
        renderer.add_section_break()
        
        # Main sections
        for section_title in ["Introduction", "Methodology", "Results"]:
            renderer.add_heading(section_title, level=2)
            renderer.add_paragraph(f"Content for {section_title}")
            
            # Add sample table
            renderer.add_table(2, 2, headers=["Item", "Value"])
        
        bytes_content = renderer.save_to_bytes()
        assert len(bytes_content) > 0


class TestErrorHandling:
    """Tests for error handling and edge cases"""
    
    def test_invalid_color_format(self):
        """Test handling invalid color format"""
        renderer = EnhancedDocxRenderer()
        renderer.create_document()
        
        # Invalid color should not raise, just be ignored
        style = TextStyle(color="INVALID")
        para = renderer.add_paragraph("Text", text_style=style)
        assert para is not None
    
    def test_very_large_table(self):
        """Test creating very large table"""
        renderer = EnhancedDocxRenderer()
        renderer.create_document()
        
        table = renderer.add_table(50, 10)
        assert len(table.rows) == 50
        assert len(table.rows[0].cells) == 10
    
    def test_long_text_content(self):
        """Test handling long text content"""
        renderer = EnhancedDocxRenderer()
        renderer.create_document()
        
        long_text = "Lorem ipsum " * 1000
        para = renderer.add_paragraph(long_text)
        assert para is not None


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
