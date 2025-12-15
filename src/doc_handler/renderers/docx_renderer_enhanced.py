"""
Enhanced DOCX Renderer with Advanced Features

Supports:
- Tables with merged cells and styling
- Images with sizing and positioning
- Text formatting (bold, italic, underline, color)
- Lists (ordered and unordered)
- Headers/footers
- Paragraph styles and alignment
- Sections and page breaks
"""

import logging
from typing import Dict, List, Optional, Tuple, Any
from pathlib import Path
from io import BytesIO
from dataclasses import dataclass

from docx import Document
from docx.shared import Pt, RGBColor, Inches, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT

logger = logging.getLogger(__name__)


@dataclass
class TextStyle:
    """Container for text styling properties"""
    bold: bool = False
    italic: bool = False
    underline: bool = False
    color: Optional[str] = None
    font_size: Optional[int] = None
    font_name: Optional[str] = None
    
    def apply_to_run(self, run):
        """Apply style properties to a document run"""
        if self.bold:
            run.bold = True
        if self.italic:
            run.italic = True
        if self.underline:
            run.underline = True
        if self.color:
            try:
                r, g, b = tuple(int(self.color.lstrip('#')[i:i+2], 16) for i in (0, 2, 4))
                run.font.color.rgb = RGBColor(r, g, b)
            except (ValueError, AttributeError):
                logger.warning(f"Invalid color format: {self.color}")
        if self.font_size:
            run.font.size = Pt(self.font_size)
        if self.font_name:
            run.font.name = self.font_name


@dataclass
class TableStyle:
    """Container for table styling properties"""
    width_percent: int = 100
    border_color: str = "000000"
    border_size: int = 1
    header_bg_color: str = "E7E6E6"
    row_height: Optional[int] = None


@dataclass
class ParagraphStyle:
    """Container for paragraph styling"""
    alignment: str = "left"  # left, center, right, justify
    line_spacing: float = 1.15
    spacing_before: int = 0
    spacing_after: int = 6
    indent_left: int = 0
    indent_right: int = 0
    indent_first: int = 0


class EnhancedDocxRenderer:
    """Enhanced DOCX rendering with advanced features"""
    
    def __init__(self):
        """Initialize renderer"""
        self.document = None
        self.logger = logging.getLogger(__name__)
    
    def create_document(self) -> Document:
        """Create a new Word document"""
        self.document = Document()
        return self.document
    
    def add_paragraph(self, text: str, 
                     style: Optional[ParagraphStyle] = None,
                     text_style: Optional[TextStyle] = None) -> Any:
        """
        Add a paragraph with optional styling
        
        Args:
            text: Paragraph text
            style: Paragraph styling
            text_style: Text run styling
            
        Returns:
            Paragraph object
        """
        if not self.document:
            raise ValueError("Document not created. Call create_document() first.")
        
        paragraph = self.document.add_paragraph(text)
        
        # Apply paragraph style
        if style:
            self._apply_paragraph_style(paragraph, style)
        
        # Apply text run style
        if text_style:
            for run in paragraph.runs:
                text_style.apply_to_run(run)
        
        return paragraph
    
    def add_heading(self, text: str, level: int = 1) -> Any:
        """
        Add a heading
        
        Args:
            text: Heading text
            level: Heading level (1-9)
            
        Returns:
            Paragraph object
        """
        if not self.document:
            raise ValueError("Document not created. Call create_document() first.")
        
        return self.document.add_heading(text, level=level)
    
    def add_table(self, rows: int, cols: int,
                 headers: Optional[List[str]] = None,
                 data: Optional[List[List[str]]] = None,
                 style_config: Optional[TableStyle] = None) -> Any:
        """
        Add a table with optional headers and data
        
        Args:
            rows: Number of rows
            cols: Number of columns
            headers: Optional header row
            data: Optional table data rows
            style_config: Table styling
            
        Returns:
            Table object
        """
        if not self.document:
            raise ValueError("Document not created. Call create_document() first.")
        
        # Adjust rows if headers provided
        total_rows = rows
        if headers:
            total_rows += 1
        
        table = self.document.add_table(rows=total_rows, cols=cols)
        table.style = 'Light Grid Accent 1'
        
        # Add headers if provided
        if headers:
            header_cells = table.rows[0].cells
            for i, header_text in enumerate(headers):
                if i < len(header_cells):
                    cell = header_cells[i]
                    cell.text = header_text
                    self._style_header_cell(cell, style_config)
        
        # Add data rows if provided
        if data:
            start_row = 1 if headers else 0
            for row_idx, row_data in enumerate(data):
                if start_row + row_idx < len(table.rows):
                    cells = table.rows[start_row + row_idx].cells
                    for col_idx, cell_text in enumerate(row_data):
                        if col_idx < len(cells):
                            cells[col_idx].text = str(cell_text)
        
        # Apply styling
        if style_config:
            self._apply_table_style(table, style_config)
        
        return table
    
    def add_image(self, image_path: str, 
                 width: Optional[float] = None,
                 height: Optional[float] = None,
                 caption: Optional[str] = None) -> Optional[Any]:
        """
        Add an image to the document
        
        Args:
            image_path: Path to image file
            width: Image width in inches (optional)
            height: Image height in inches (optional)
            caption: Optional caption text
            
        Returns:
            Paragraph containing the image
        """
        if not self.document:
            raise ValueError("Document not created. Call create_document() first.")
        
        try:
            path = Path(image_path)
            if not path.exists():
                logger.warning(f"Image not found: {image_path}")
                return None
            
            paragraph = self.document.add_paragraph()
            run = paragraph.add_run()
            
            # Add image with size constraints
            if width and height:
                picture = run.add_picture(str(path), width=Inches(width), height=Inches(height))
            elif width:
                picture = run.add_picture(str(path), width=Inches(width))
            elif height:
                picture = run.add_picture(str(path), height=Inches(height))
            else:
                picture = run.add_picture(str(path))
            
            # Add caption if provided
            if caption:
                caption_para = self.document.add_paragraph(caption)
                caption_para.style = 'Caption'
            
            return paragraph
        
        except Exception as e:
            logger.error(f"Error adding image {image_path}: {e}")
            return None
    
    def add_list(self, items: List[str], ordered: bool = False,
                level: int = 0) -> List[Any]:
        """
        Add an ordered or unordered list
        
        Args:
            items: List items
            ordered: True for ordered, False for unordered
            level: List indentation level
            
        Returns:
            List of paragraph objects
        """
        if not self.document:
            raise ValueError("Document not created. Call create_document() first.")
        
        paragraphs = []
        style = 'List Number' if ordered else 'List Bullet'
        
        for item in items:
            paragraph = self.document.add_paragraph(item, style=style)
            # Set indent level
            if level > 0:
                paragraph.paragraph_format.left_indent = Inches(0.5 * level)
            paragraphs.append(paragraph)
        
        return paragraphs
    
    def add_section_break(self):
        """Add a section (page) break"""
        if not self.document:
            raise ValueError("Document not created. Call create_document() first.")
        
        self.document.add_page_break()
    
    def add_header(self, text: str) -> Any:
        """Add header to all pages"""
        if not self.document:
            raise ValueError("Document not created. Call create_document() first.")
        
        section = self.document.sections[0]
        header = section.header
        header_paragraph = header.paragraphs[0]
        header_paragraph.text = text
        return header_paragraph
    
    def add_footer(self, text: str) -> Any:
        """Add footer to all pages"""
        if not self.document:
            raise ValueError("Document not created. Call create_document() first.")
        
        section = self.document.sections[0]
        footer = section.footer
        footer_paragraph = footer.paragraphs[0]
        footer_paragraph.text = text
        return footer_paragraph
    
    def set_document_properties(self, title: str = "", 
                                author: str = "",
                                subject: str = "",
                                keywords: str = "") -> None:
        """Set document metadata properties"""
        if not self.document:
            raise ValueError("Document not created. Call create_document() first.")
        
        props = self.document.core_properties
        if title:
            props.title = title
        if author:
            props.author = author
        if subject:
            props.subject = subject
        if keywords:
            props.keywords = keywords
    
    def save(self, output_path: str) -> bool:
        """
        Save document to file
        
        Args:
            output_path: Path to save DOCX file
            
        Returns:
            True if successful
        """
        if not self.document:
            raise ValueError("Document not created. Call create_document() first.")
        
        try:
            self.document.save(output_path)
            logger.info(f"Document saved to {output_path}")
            return True
        except Exception as e:
            logger.error(f"Error saving document: {e}")
            return False
    
    def save_to_bytes(self) -> bytes:
        """
        Save document to bytes
        
        Returns:
            Document as bytes
        """
        if not self.document:
            raise ValueError("Document not created. Call create_document() first.")
        
        byte_stream = BytesIO()
        self.document.save(byte_stream)
        byte_stream.seek(0)
        return byte_stream.getvalue()
    
    def _apply_paragraph_style(self, paragraph, style: ParagraphStyle) -> None:
        """Apply paragraph styling"""
        pPr = paragraph._element.get_or_add_pPr()
        
        # Alignment
        alignment_map = {
            'left': WD_ALIGN_PARAGRAPH.LEFT,
            'center': WD_ALIGN_PARAGRAPH.CENTER,
            'right': WD_ALIGN_PARAGRAPH.RIGHT,
            'justify': WD_ALIGN_PARAGRAPH.JUSTIFY
        }
        paragraph.alignment = alignment_map.get(style.alignment, WD_ALIGN_PARAGRAPH.LEFT)
        
        # Line spacing
        paragraph.paragraph_format.line_spacing = style.line_spacing
        
        # Space before/after
        paragraph.paragraph_format.space_before = Pt(style.spacing_before)
        paragraph.paragraph_format.space_after = Pt(style.spacing_after)
        
        # Indentation
        if style.indent_left:
            paragraph.paragraph_format.left_indent = Inches(style.indent_left / 72.0)
        if style.indent_right:
            paragraph.paragraph_format.right_indent = Inches(style.indent_right / 72.0)
        if style.indent_first:
            paragraph.paragraph_format.first_line_indent = Inches(style.indent_first / 72.0)
    
    def _style_header_cell(self, cell, style_config: Optional[TableStyle] = None) -> None:
        """Style a table header cell"""
        # Set background color
        if style_config:
            shading_elm = OxmlElement('w:shd')
            shading_elm.set(qn('w:fill'), style_config.header_bg_color)
            cell._element.get_or_add_tcPr().append(shading_elm)
        
        # Make text bold
        for paragraph in cell.paragraphs:
            for run in paragraph.runs:
                run.bold = True
    
    def _apply_table_style(self, table, style: TableStyle) -> None:
        """Apply table styling"""
        # Set column widths
        if style.width_percent < 100:
            tblW = table._element.tblPr.tblW
            tblW.w = int(10000 * style.width_percent / 100)
        
        # Set row heights if specified
        if style.row_height:
            for row in table.rows:
                row.height = Cm(style.row_height)
        
        # Apply border styling
        self._set_table_borders(table, style.border_color, style.border_size)
    
    def _set_table_borders(self, table, color: str = "000000", size: int = 1) -> None:
        """Set table borders"""
        tbl = table._tbl
        tblPr = tbl.tblPr
        
        # Remove existing borders
        tblBorders = tblPr.find(qn('w:tblBorders'))
        if tblBorders is not None:
            tblPr.remove(tblBorders)
        
        # Create new borders element
        tblBorders = OxmlElement('w:tblBorders')
        
        border_names = ['top', 'left', 'bottom', 'right', 'insideH', 'insideV']
        for border_name in border_names:
            border = OxmlElement(f'w:{border_name}')
            border.set(qn('w:val'), 'single')
            border.set(qn('w:sz'), str(size * 4))
            border.set(qn('w:space'), '0')
            border.set(qn('w:color'), color)
            tblBorders.append(border)
        
        tblPr.append(tblBorders)


def create_enhanced_renderer() -> EnhancedDocxRenderer:
    """Factory function to create renderer instance"""
    return EnhancedDocxRenderer()
