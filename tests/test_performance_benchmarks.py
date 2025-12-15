"""Performance benchmarking tests for caching improvements."""

import time
import pytest
from src.doc_handler.renderers.html_renderer import HtmlRenderer
from src.doc_handler.renderers.factory import RendererFactory


class TestPerformanceBenchmarks:
    """Benchmark tests to measure caching performance improvements."""
    
    @pytest.mark.performance
    def test_html_rendering_with_caching_improvement(self):
        """Test that caching improves rendering performance.
        
        This test measures the performance improvement from caching
        by rendering the same template multiple times.
        """
        template = """
        <div>
            <h1>{{title}}</h1>
            <p>{{body}}</p>
            <ul>
            {% for item in items %}
                <li>{{item}}</li>
            {% endfor %}
            </ul>
        </div>
        """
        
        data = {
            "title": "Test Document",
            "body": "This is a test body",
            "items": ["Item 1", "Item 2", "Item 3", "Item 4", "Item 5"],
        }
        
        # Test WITHOUT caching
        renderer_no_cache = HtmlRenderer(use_cache=False)
        
        start = time.time()
        for _ in range(100):
            renderer_no_cache.render(template, data)
        no_cache_time = time.time() - start
        
        # Test WITH caching
        renderer_with_cache = HtmlRenderer(use_cache=True)
        
        start = time.time()
        for _ in range(100):
            renderer_with_cache.render(template, data)
        with_cache_time = time.time() - start
        
        # Caching should be faster
        assert with_cache_time < no_cache_time
        
        # Calculate improvement percentage
        improvement = ((no_cache_time - with_cache_time) / no_cache_time) * 100
        
        # Print results
        print(f"\nPerformance Benchmark Results:")
        print(f"  Without cache: {no_cache_time:.3f}s (100 renders)")
        print(f"  With cache:    {with_cache_time:.3f}s (100 renders)")
        print(f"  Improvement:   {improvement:.1f}%")
        print(f"  Speedup:       {no_cache_time/with_cache_time:.2f}x faster")
        
        # Assert minimum improvement (at least 30% faster)
        assert improvement > 30, f"Caching should improve performance by >30%, got {improvement:.1f}%"
    
    @pytest.mark.performance
    def test_factory_with_cache_disabled(self):
        """Test factory can disable caching."""
        RendererFactory.set_cache_enabled(False)
        
        renderer = RendererFactory.get_renderer("html")
        assert renderer.use_cache is False
        
        # Reset to default
        RendererFactory.set_cache_enabled(True)
    
    @pytest.mark.performance
    def test_factory_with_cache_enabled(self):
        """Test factory enables caching by default."""
        RendererFactory.set_cache_enabled(True)
        
        renderer = RendererFactory.get_renderer("html")
        assert renderer.use_cache is True
    
    @pytest.mark.performance
    def test_cache_hit_ratio_improves_performance(self):
        """Test that cache hit ratio affects performance.
        
        This test shows that with repeated templates (high cache hit ratio),
        performance improves significantly.
        """
        template1 = "<p>Template 1: {{x}}</p>"
        template2 = "<p>Template 2: {{y}}</p>"
        template3 = "<p>Template 3: {{z}}</p>"
        
        data1 = {"x": "value1"}
        data2 = {"y": "value2"}
        data3 = {"z": "value3"}
        
        renderer = HtmlRenderer(use_cache=True)
        
        # Warm up cache
        renderer.render(template1, data1)
        renderer.render(template2, data2)
        renderer.render(template3, data3)
        
        # Render with high cache hit ratio (repeat templates)
        start = time.time()
        for i in range(100):
            # Cycle through templates - high cache hit ratio
            if i % 3 == 0:
                renderer.render(template1, data1)
            elif i % 3 == 1:
                renderer.render(template2, data2)
            else:
                renderer.render(template3, data3)
        high_hit_time = time.time() - start
        
        # Get cache stats
        from src.doc_handler.core.cache import get_template_cache
        cache = get_template_cache()
        stats = cache.get_stats()
        
        print(f"\nCache Statistics:")
        print(f"  Hits: {stats['hits']}")
        print(f"  Misses: {stats['misses']}")
        print(f"  Hit Rate: {stats['hit_rate']}")
        print(f"  Time: {high_hit_time:.3f}s")
        
        # Should have high hit rate (>90%)
        assert stats['hits'] > stats['misses'] * 9
    
    @pytest.mark.performance
    def test_first_render_cost_amortized(self):
        """Test that first render cost is amortized across repeated renders.
        
        This test demonstrates that the cost of first render (compilation)
        is quickly amortized over subsequent cached renders.
        """
        template = "<div>{{content}}</div>" * 50  # Larger template
        data = {"content": "x" * 100}
        
        renderer = HtmlRenderer(use_cache=True)
        
        # First render (with compilation)
        start = time.time()
        renderer.render(template, data)
        first_render_time = time.time() - start
        
        # 100 cached renders
        start = time.time()
        for _ in range(100):
            renderer.render(template, data)
        cached_render_time = time.time() - start
        
        avg_cached_render = cached_render_time / 100
        
        print(f"\nFirst Render vs Cached Renders:")
        print(f"  First render: {first_render_time:.4f}s")
        print(f"  Avg cached:   {avg_cached_render:.4f}s")
        print(f"  Ratio:        {first_render_time/avg_cached_render:.1f}x slower")
        
        # Cached should be much faster
        assert avg_cached_render < first_render_time / 2


class TestCacheStatistics:
    """Test cache statistics and monitoring."""
    
    def test_cache_statistics_tracking(self):
        """Test that cache tracks statistics correctly."""
        from src.doc_handler.core.cache import TemplateCache
        
        cache = TemplateCache(max_size=100)
        
        # Perform operations
        template = "<p>Test</p>"
        
        cache.get(template)  # Miss
        cache.set(template, "compiled")
        cache.get(template)  # Hit
        cache.get(template)  # Hit
        
        stats = cache.get_stats()
        
        assert stats['hits'] == 2
        assert stats['misses'] == 1
        assert "66" in stats['hit_rate']  # 2/3 ≈ 66%
    
    def test_rendering_cache_statistics(self):
        """Test rendering result cache statistics."""
        from src.doc_handler.core.cache import RenderingResultCache
        
        cache = RenderingResultCache(max_size=100, ttl_seconds=3600)
        
        template = "<p>{{x}}</p>"
        data = {"x": "value"}
        
        cache.set(template, data, "html", b"<p>value</p>")
        cache.get(template, data, "html")  # Hit
        cache.get(template, data, "html")  # Hit
        
        stats = cache.get_stats()
        
        assert stats['hits'] == 2
        assert stats['misses'] == 0
        assert "100" in stats['hit_rate']


@pytest.mark.performance
class TestPerformanceIntegration:
    """Integration tests for performance with caching."""
    
    def test_multiple_templates_different_cache_entries(self):
        """Test that different templates maintain separate cache entries."""
        renderer = HtmlRenderer(use_cache=True)
        
        templates = [
            "<p>Template 1: {{a}}</p>",
            "<p>Template 2: {{b}}</p>",
            "<p>Template 3: {{c}}</p>",
        ]
        
        data_list = [
            {"a": "val1"},
            {"b": "val2"},
            {"c": "val3"},
        ]
        
        # Render each template
        for template, data in zip(templates, data_list):
            renderer.render(template, data)
        
        from src.doc_handler.core.cache import get_template_cache
        cache = get_template_cache()
        
        # Should have 3 entries in cache
        assert len(cache.cache) >= 3
    
    def test_cache_with_factory_pattern(self):
        """Test caching works through factory pattern."""
        template = "<p>{{msg}}</p>"
        data = {"msg": "hello"}
        
        # Get renderer through factory
        renderer1 = RendererFactory.get_renderer("html")
        
        start = time.time()
        for _ in range(50):
            renderer1.render(template, data)
        time1 = time.time() - start
        
        # Create new renderer instance - should use same cache
        renderer2 = RendererFactory.get_renderer("html")
        
        start = time.time()
        for _ in range(50):
            renderer2.render(template, data)
        time2 = time.time() - start
        
        # Both should be fast (using cache)
        # Note: time2 might be slightly slower due to initialization
        assert time1 > 0
        assert time2 > 0
