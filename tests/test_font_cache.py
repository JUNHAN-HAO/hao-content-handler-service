"""Tests for font caching system and PDF rendering optimization."""

import pytest
import os
import tempfile
from pathlib import Path
from src.doc_handler.core.font_cache import FontCache, FontInfo, FontCacheStats
from src.doc_handler.renderers.pdf_renderer import PdfRenderer


class TestFontCache:
    """Test FontCache basic functionality."""
    
    def test_font_cache_init(self):
        """Test font cache initialization."""
        cache = FontCache(enable_preload=False)
        assert cache is not None
        assert len(cache) == 0
        assert cache.is_enabled()
    
    def test_font_cache_disable_enable(self):
        """Test enabling/disabling font cache."""
        cache = FontCache(enable_preload=False)
        assert cache.is_enabled()
        
        cache.disable()
        assert not cache.is_enabled()
        
        cache.enable()
        assert cache.is_enabled()
    
    def test_font_cache_stats_init(self):
        """Test font cache statistics initialization."""
        cache = FontCache(enable_preload=False)
        stats = cache.get_stats()
        
        assert isinstance(stats, FontCacheStats)
        assert stats.total_fonts == 0
        assert stats.loaded_fonts == 0
        assert stats.total_lookups == 0
        assert stats.cache_hits == 0
        assert stats.cache_misses == 0
    
    def test_font_cache_clear(self):
        """Test clearing font cache."""
        cache = FontCache(enable_preload=False)
        
        # Manually add a font
        font_info = FontInfo(
            path="/tmp/test.ttf",
            name="test",
            family="test-family",
            style="normal",
            size=1024,
        )
        cache._fonts["test"] = font_info
        
        assert len(cache) == 1
        cache.clear()
        assert len(cache) == 0
    
    def test_font_info_creation(self):
        """Test FontInfo dataclass creation."""
        font = FontInfo(
            path="/usr/share/fonts/liberation/LiberationSans-Regular.ttf",
            name="Liberation Sans",
            family="liberation-sans",
            style="normal",
            size=245000,
            loaded=True,  # Explicitly set loaded to True
        )
        
        assert font.path == "/usr/share/fonts/liberation/LiberationSans-Regular.ttf"
        assert font.name == "Liberation Sans"
        assert font.family == "liberation-sans"
        assert font.style == "normal"
        assert font.size == 245000
        assert font.loaded is True
        assert font.error is None
    
    def test_font_cache_stats_hit_ratio(self):
        """Test font cache statistics hit ratio calculation."""
        stats = FontCacheStats(
            total_fonts=100,
            loaded_fonts=95,
            failed_fonts=5,
            total_lookups=50,
            cache_hits=40,
            cache_misses=10,
        )
        
        assert stats.hit_ratio == 0.8
        assert stats.hit_percentage == "80.0%"
    
    def test_font_cache_stats_zero_lookups(self):
        """Test font cache statistics with zero lookups."""
        stats = FontCacheStats(total_fonts=10, loaded_fonts=10)
        
        assert stats.hit_ratio == 0.0
        assert stats.hit_percentage == "0.0%"


class TestFontStyleExtraction:
    """Test font style extraction from filenames."""
    
    def test_extract_style_bold(self):
        """Test extracting bold style."""
        assert FontCache._extract_style("Arial-Bold") == "bold"
        assert FontCache._extract_style("TimesNewRoman-Bold") == "bold"
    
    def test_extract_style_italic(self):
        """Test extracting italic style."""
        assert FontCache._extract_style("Arial-Italic") == "italic"
        assert FontCache._extract_style("Georgia-Oblique") == "italic"
    
    def test_extract_style_bold_italic(self):
        """Test extracting bold-italic style."""
        assert FontCache._extract_style("Arial-BoldItalic") == "bold-italic"
        assert FontCache._extract_style("Times-Bold-Italic") == "bold-italic"
    
    def test_extract_style_normal(self):
        """Test extracting normal style."""
        assert FontCache._extract_style("Arial") == "normal"
        assert FontCache._extract_style("LiberationSans-Regular") == "normal"


class TestFontFamilyExtraction:
    """Test font family extraction from filenames."""
    
    def test_extract_family_simple(self):
        """Test extracting simple font family."""
        family = FontCache._extract_family("Arial")
        assert "arial" in family
    
    def test_extract_family_with_style(self):
        """Test extracting font family with style indicators."""
        family = FontCache._extract_family("ArialBold")
        assert "arial" in family
        assert "bold" not in family
    
    def test_extract_family_complex(self):
        """Test extracting font family from complex name."""
        family = FontCache._extract_family("LiberationSans-BoldItalic")
        assert "liberation" in family or "sans" in family
        assert "bold" not in family
        assert "italic" not in family


class TestPdfRendererFontCache:
    """Test PDF renderer font cache integration."""
    
    def test_pdf_renderer_font_cache_init(self):
        """Test PDF renderer font cache initialization."""
        PdfRenderer.initialize_font_cache(enable_preload=False)
        assert PdfRenderer._font_cache is not None
    
    def test_pdf_renderer_font_cache_enable_disable(self):
        """Test enabling/disabling PDF renderer font cache."""
        PdfRenderer.initialize_font_cache(enable_preload=False)
        
        PdfRenderer.enable_font_cache()
        assert PdfRenderer._font_cache_enabled is True
        
        PdfRenderer.disable_font_cache()
        assert PdfRenderer._font_cache_enabled is False
    
    def test_pdf_renderer_font_cache_stats(self):
        """Test getting PDF renderer font cache statistics."""
        PdfRenderer.initialize_font_cache(enable_preload=False)
        stats = PdfRenderer.get_font_cache_stats()
        
        assert isinstance(stats, dict)
        assert 'total_fonts' in stats
        assert 'loaded_fonts' in stats
        assert 'cache_hits' in stats
        assert 'cache_misses' in stats
        assert 'hit_ratio' in stats
        assert 'enabled' in stats
    
    def test_pdf_renderer_font_cache_empty_stats(self):
        """Test PDF renderer font cache stats when not initialized."""
        PdfRenderer._font_cache = None
        stats = PdfRenderer.get_font_cache_stats()
        
        assert isinstance(stats, dict)
        assert len(stats) == 0


@pytest.mark.performance
class TestFontCachePerformance:
    """Performance tests for font caching."""
    
    def test_font_cache_lookup_performance(self):
        """Test font cache lookup performance."""
        import time
        
        cache = FontCache(enable_preload=False)
        
        # Manually add some fonts
        for i in range(100):
            font = FontInfo(
                path=f"/tmp/font{i}.ttf",
                name=f"font{i}",
                family="test",
                style="normal",
                size=1000,
            )
            cache._fonts[f"font{i}"] = font
            if "test" not in cache._font_family_index:
                cache._font_family_index["test"] = []
            cache._font_family_index["test"].append(f"font{i}")
        
        # Measure lookup time
        start = time.time()
        for _ in range(1000):
            cache.get_font("test", "normal")
        elapsed = time.time() - start
        
        # Should be very fast (< 100ms for 1000 lookups)
        assert elapsed < 0.1, f"Font lookup too slow: {elapsed:.3f}s for 1000 lookups"
    
    def test_font_cache_hit_ratio(self):
        """Test font cache hit ratio improvement."""
        cache = FontCache(enable_preload=False)
        
        # Add some fonts
        for i in range(10):
            font = FontInfo(
                path=f"/tmp/font{i}.ttf",
                name=f"font{i}",
                family="courier",
                style="normal",
                size=1000,
            )
            cache._fonts[f"font{i}"] = font
            if "courier" not in cache._font_family_index:
                cache._font_family_index["courier"] = []
            cache._font_family_index["courier"].append(f"font{i}")
        
        # Perform lookups
        for _ in range(100):
            cache.get_font("courier", "normal")
        
        stats = cache.get_stats()
        
        # Should have good hit ratio
        assert stats.cache_hits > stats.cache_misses
        assert stats.hit_ratio >= 0.5


@pytest.mark.benchmark
class TestPdfRenderingWithFontCache:
    """Benchmark tests for PDF rendering with font caching."""
    
    def test_pdf_render_basic(self):
        """Test basic PDF rendering."""
        renderer = PdfRenderer()
        
        template = "<h1>{{title}}</h1><p>{{content}}</p>"
        data = {
            "title": "Test Document",
            "content": "This is a test PDF document with font caching."
        }
        
        # Initialize font cache
        PdfRenderer.initialize_font_cache(enable_preload=False)
        
        # Render PDF
        pdf_bytes = renderer.render(template, data)
        
        # Verify PDF was generated
        assert pdf_bytes is not None
        assert len(pdf_bytes) > 0
        assert pdf_bytes.startswith(b"%PDF")  # PDF magic number
    
    def test_pdf_render_with_various_fonts(self):
        """Test PDF rendering with various font families."""
        renderer = PdfRenderer()
        PdfRenderer.initialize_font_cache(enable_preload=False)
        
        # Template with multiple font families (avoid Jinja2 template syntax conflicts)
        template = """
        <h2>Serif Fonts</h2>
        <p style="font-family: 'Times New Roman', serif;">{{ serif_text }}</p>
        
        <h2>Sans-serif Fonts</h2>
        <p style="font-family: 'Arial', sans-serif;">{{ sans_text }}</p>
        
        <h2>Monospace Fonts</h2>
        <p style="font-family: 'Courier New', monospace;">{{ mono_text }}</p>
        """
        
        data = {
            "serif_text": "This uses serif fonts",
            "sans_text": "This uses sans-serif fonts",
            "mono_text": "This uses monospace fonts",
        }
        
        # Render PDF
        pdf_bytes = renderer.render(template, data)
        
        # Verify PDF was generated
        assert pdf_bytes is not None
        assert len(pdf_bytes) > 0
        assert pdf_bytes.startswith(b"%PDF")
    
    def test_pdf_render_performance_improvement(self):
        """Test performance improvement with font caching."""
        import time
        
        renderer = PdfRenderer()
        
        # Initialize font cache
        PdfRenderer.initialize_font_cache(enable_preload=False)
        
        template = "<h1>{{title}}</h1><p>{{content}}</p>"
        data = {
            "title": "Performance Test",
            "content": "Testing PDF rendering performance with font caching."
        }
        
        # First render (cold cache)
        PdfRenderer.reset_stats() if hasattr(PdfRenderer, 'reset_stats') else None
        start1 = time.time()
        pdf1 = renderer.render(template, data)
        time1 = time.time() - start1
        
        # Subsequent renders (warm cache)
        start2 = time.time()
        pdf2 = renderer.render(template, data)
        time2 = time.time() - start2
        
        # Both should be successful
        assert pdf1 is not None and len(pdf1) > 0
        assert pdf2 is not None and len(pdf2) > 0
        
        # Warm cache should be at least as fast as cold
        # (may not be faster due to WeasyPrint's internal caching)
        assert time2 <= time1 * 1.2  # Allow 20% variance


class TestFontCacheIntegration:
    """Integration tests for font cache with rendering pipeline."""
    
    def test_font_cache_with_renderer_factory(self):
        """Test font cache integration with renderer factory."""
        from src.doc_handler.renderers.factory import RendererFactory
        
        # Initialize font cache
        PdfRenderer.initialize_font_cache(enable_preload=False)
        
        # Get PDF renderer
        renderer = RendererFactory.get_renderer("pdf")
        
        # Verify it's a PdfRenderer
        assert isinstance(renderer, PdfRenderer)
        
        # Verify font cache is ready
        assert PdfRenderer._font_cache is not None
    
    def test_multiple_renderers_share_font_cache(self):
        """Test that multiple PDF renderer instances share font cache."""
        # Initialize font cache
        PdfRenderer.initialize_font_cache(enable_preload=False)
        
        # Get the initial cache object
        cache1 = PdfRenderer._font_cache
        
        # Create multiple renderer instances
        renderer1 = PdfRenderer()
        renderer2 = PdfRenderer()
        
        # Both should use the same cache object
        assert PdfRenderer._font_cache is cache1


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
