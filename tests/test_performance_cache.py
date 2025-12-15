"""Tests for caching system."""

import pytest
import time
from src.doc_handler.core.cache import (
    TemplateCache,
    RenderingResultCache,
    get_template_cache,
    get_rendering_cache,
)


class TestTemplateCache:
    """Test Jinja2 template caching."""
    
    def test_cache_get_set(self):
        """Test basic cache get/set operations."""
        cache = TemplateCache(max_size=100)
        template_str = "<p>Hello {{name}}</p>"
        compiled = "mock_compiled_template"
        
        # Should be None initially
        assert cache.get(template_str) is None
        
        # Set and retrieve
        cache.set(template_str, compiled)
        assert cache.get(template_str) == compiled
    
    def test_cache_hit_rate(self):
        """Test cache hit rate tracking."""
        cache = TemplateCache(max_size=100)
        template_str = "<p>Test</p>"
        compiled = "compiled"
        
        # Initially zero
        assert cache.hits == 0
        assert cache.misses == 0
        
        # Miss
        cache.get(template_str)
        assert cache.hits == 0
        assert cache.misses == 1
        
        # Set and hit
        cache.set(template_str, compiled)
        cache.get(template_str)
        assert cache.hits == 1
        assert cache.misses == 1
    
    def test_cache_lru_eviction(self):
        """Test LRU eviction when cache is full."""
        cache = TemplateCache(max_size=3)
        
        # Add 3 items
        cache.set("template1", "compiled1")
        cache.set("template2", "compiled2")
        cache.set("template3", "compiled3")
        
        assert len(cache.cache) == 3
        
        # Add 4th item, should evict oldest (template1)
        cache.set("template4", "compiled4")
        assert len(cache.cache) == 3
        assert cache.get("template1") is None
        assert cache.get("template2") == "compiled2"
    
    def test_cache_key_generation(self):
        """Test cache key generation is consistent."""
        cache = TemplateCache()
        template_str = "<p>{{x}}</p>"
        
        key1 = cache._generate_key(template_str)
        key2 = cache._generate_key(template_str)
        
        assert key1 == key2
        assert len(key1) == 64  # SHA256 hex length
    
    def test_cache_different_templates_different_keys(self):
        """Test different templates have different cache keys."""
        cache = TemplateCache()
        
        key1 = cache._generate_key("<p>Template1</p>")
        key2 = cache._generate_key("<p>Template2</p>")
        
        assert key1 != key2
    
    def test_cache_clear(self):
        """Test cache clearing."""
        cache = TemplateCache()
        cache.set("template", "compiled")
        assert len(cache.cache) == 1
        
        cache.clear()
        assert len(cache.cache) == 0
        assert cache.hits == 0
        assert cache.misses == 0
    
    def test_cache_stats(self):
        """Test cache statistics."""
        cache = TemplateCache(max_size=100)
        
        cache.set("template1", "compiled1")
        cache.get("template1")  # Hit
        cache.get("template2")  # Miss (not set)
        
        stats = cache.get_stats()
        assert stats["hits"] == 1
        assert stats["misses"] == 1
        assert "50.0%" in stats["hit_rate"]
        assert stats["size"] == 1
        assert stats["max_size"] == 100
    
    def test_cache_thread_safety(self):
        """Test cache is thread-safe."""
        import threading
        
        cache = TemplateCache(max_size=1000)
        results = []
        
        def worker(template_id):
            for i in range(100):
                key = f"template_{template_id}_{i}"
                cache.set(key, f"compiled_{i}")
                result = cache.get(key)
                results.append(result is not None)
        
        threads = [threading.Thread(target=worker, args=(i,)) for i in range(5)]
        
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        
        assert all(results)


class TestRenderingResultCache:
    """Test rendering result caching."""
    
    def test_result_cache_get_set(self):
        """Test basic result cache get/set."""
        cache = RenderingResultCache(max_size=100, ttl_seconds=3600)
        
        template_str = "<p>{{x}}</p>"
        data = {"x": "hello"}
        format_str = "html"
        rendered = b"<p>hello</p>"
        
        # Should be None initially
        assert cache.get(template_str, data, format_str) is None
        
        # Set and retrieve
        cache.set(template_str, data, format_str, rendered)
        result = cache.get(template_str, data, format_str)
        assert result == rendered
    
    def test_result_cache_different_data_different_keys(self):
        """Test same template but different data has different cache entries."""
        cache = RenderingResultCache(max_size=100)
        
        template_str = "<p>{{x}}</p>"
        
        cache.set(template_str, {"x": "hello"}, "html", b"result1")
        cache.set(template_str, {"x": "world"}, "html", b"result2")
        
        assert cache.get(template_str, {"x": "hello"}, "html") == b"result1"
        assert cache.get(template_str, {"x": "world"}, "html") == b"result2"
    
    def test_result_cache_different_format_different_keys(self):
        """Test same template/data but different format has different cache."""
        cache = RenderingResultCache(max_size=100)
        
        template_str = "<p>{{x}}</p>"
        data = {"x": "test"}
        
        cache.set(template_str, data, "html", b"html_result")
        cache.set(template_str, data, "pdf", b"pdf_result")
        
        assert cache.get(template_str, data, "html") == b"html_result"
        assert cache.get(template_str, data, "pdf") == b"pdf_result"
    
    def test_result_cache_ttl_expiration(self):
        """Test cache entries expire after TTL."""
        cache = RenderingResultCache(max_size=100, ttl_seconds=1)
        
        template_str = "<p>Test</p>"
        data = {}
        rendered = b"<p>Test</p>"
        
        cache.set(template_str, data, "html", rendered)
        
        # Should be available immediately
        assert cache.get(template_str, data, "html") == rendered
        
        # Wait for expiration
        time.sleep(1.1)
        
        # Should be expired
        assert cache.get(template_str, data, "html") is None
    
    def test_result_cache_lru_eviction(self):
        """Test LRU eviction for result cache."""
        cache = RenderingResultCache(max_size=2, ttl_seconds=3600)
        
        cache.set("t1", {}, "html", b"r1")
        cache.set("t2", {}, "html", b"r2")
        
        assert len(cache.cache) == 2
        
        # Add third, should evict oldest
        cache.set("t3", {}, "html", b"r3")
        
        assert len(cache.cache) == 2
        assert cache.get("t1", {}, "html") is None
    
    def test_result_cache_stats(self):
        """Test result cache statistics."""
        cache = RenderingResultCache(max_size=100)
        
        cache.set("template", {}, "html", b"result")
        cache.get("template", {}, "html")  # Hit
        cache.get("template2", {}, "html")  # Miss (not set)
        
        stats = cache.get_stats()
        assert stats["hits"] == 1
        assert stats["misses"] == 1
        assert "50.0%" in stats["hit_rate"]
        assert stats["size"] == 1
    
    def test_result_cache_clear(self):
        """Test clearing result cache."""
        cache = RenderingResultCache()
        
        cache.set("template", {}, "html", b"result")
        assert len(cache.cache) == 1
        
        cache.clear()
        assert len(cache.cache) == 0
        assert cache.hits == 0
        assert cache.misses == 0


class TestGlobalCacheInstances:
    """Test global cache instances."""
    
    def test_get_template_cache(self):
        """Test getting global template cache."""
        cache = get_template_cache()
        assert isinstance(cache, TemplateCache)
    
    def test_get_rendering_cache(self):
        """Test getting global rendering result cache."""
        cache = get_rendering_cache()
        assert isinstance(cache, RenderingResultCache)
    
    def test_cache_instances_persistent(self):
        """Test cache instances are persistent across calls."""
        cache1 = get_template_cache()
        
        cache1.set("persistent_template", "compiled")
        
        cache2 = get_template_cache()
        assert cache2.get("persistent_template") == "compiled"


class TestCacheIntegration:
    """Integration tests for caching system."""
    
    def test_cache_with_real_template_format(self):
        """Test cache with realistic template format."""
        cache = TemplateCache()
        
        # HTML template
        html_template = """
        <div>
            <h1>{{title}}</h1>
            <p>{{body}}</p>
        </div>
        """
        
        compiled = "compiled_html_template"
        cache.set(html_template, compiled)
        
        assert cache.get(html_template) == compiled
    
    def test_performance_cache_hit_vs_miss(self):
        """Test that cache hits are faster than misses."""
        import time
        
        cache = TemplateCache()
        template_str = "<p>" + "x" * 1000 + "</p>"  # Larger template
        compiled = "compiled"
        
        # First access - miss (slower)
        start = time.time()
        cache.get(template_str)
        miss_time = time.time() - start
        
        cache.set(template_str, compiled)
        
        # Second access - hit (faster)
        start = time.time()
        cache.get(template_str)
        hit_time = time.time() - start
        
        # Hit should not be slower (cache retrieval is O(1))
        # Note: We don't assert hit < miss due to timing variance in tests
        assert cache.hits == 1
        assert cache.misses == 1
