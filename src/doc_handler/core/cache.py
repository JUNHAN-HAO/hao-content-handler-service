"""Template and rendering result caching system.

This module provides caching functionality for:
- Compiled Jinja2 templates (HTML)
- Markdown parsed templates (DOCX)
- Rendering results (all formats)
"""

from typing import Optional, Any, Dict, Tuple
from functools import lru_cache
import hashlib
import threading


class TemplateCache:
    """In-memory LRU cache for compiled Jinja2 templates.
    
    This cache stores compiled Jinja2 template objects to avoid
    recompilation on repeated rendering requests.
    
    Thread-safe using threading.Lock.
    """
    
    def __init__(self, max_size: int = 1000):
        """Initialize template cache.
        
        Args:
            max_size: Maximum number of cached templates (default: 1000)
        """
        self.cache: Dict[str, Any] = {}
        self.max_size = max_size
        self._lock = threading.Lock()
        self.hits = 0
        self.misses = 0
    
    def _generate_key(self, template_str: str) -> str:
        """Generate cache key from template string.
        
        Args:
            template_str: Template content
            
        Returns:
            Hashed cache key (SHA256)
        """
        return hashlib.sha256(template_str.encode()).hexdigest()
    
    def get(self, template_str: str) -> Optional[Any]:
        """Get compiled template from cache.
        
        Args:
            template_str: Template content
            
        Returns:
            Compiled template object or None if not in cache
        """
        key = self._generate_key(template_str)
        
        with self._lock:
            if key in self.cache:
                self.hits += 1
                return self.cache[key]
            
            self.misses += 1
            return None
    
    def set(self, template_str: str, compiled_template: Any) -> None:
        """Store compiled template in cache.
        
        Args:
            template_str: Template content
            compiled_template: Compiled template object
        """
        key = self._generate_key(template_str)
        
        with self._lock:
            # Simple LRU: remove oldest if at capacity
            if len(self.cache) >= self.max_size and key not in self.cache:
                # Remove first key (oldest in insertion order)
                oldest_key = next(iter(self.cache))
                del self.cache[oldest_key]
            
            self.cache[key] = compiled_template
    
    def clear(self) -> None:
        """Clear all cached templates."""
        with self._lock:
            self.cache.clear()
            self.hits = 0
            self.misses = 0
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics.
        
        Returns:
            Dictionary with cache stats
        """
        total = self.hits + self.misses
        hit_rate = (self.hits / total * 100) if total > 0 else 0
        
        with self._lock:
            return {
                "hits": self.hits,
                "misses": self.misses,
                "hit_rate": f"{hit_rate:.1f}%",
                "size": len(self.cache),
                "max_size": self.max_size,
            }


class RenderingResultCache:
    """Cache for rendering results (byte content).
    
    This cache stores rendered document bytes to avoid re-rendering
    identical requests.
    
    Key: (template_hash, data_hash, format)
    Value: (rendered_bytes, timestamp)
    """
    
    def __init__(self, max_size: int = 500, ttl_seconds: int = 3600):
        """Initialize rendering result cache.
        
        Args:
            max_size: Maximum number of cached results
            ttl_seconds: Time-to-live for cached results (seconds)
        """
        self.cache: Dict[str, Tuple[bytes, float]] = {}
        self.max_size = max_size
        self.ttl_seconds = ttl_seconds
        self._lock = threading.Lock()
        self.hits = 0
        self.misses = 0
    
    def _generate_key(
        self, 
        template_str: str, 
        data: Dict[str, Any], 
        format_str: str
    ) -> str:
        """Generate cache key from template, data, and format.
        
        Args:
            template_str: Template content
            data: Template data/context
            format_str: Output format (html, docx, pdf)
            
        Returns:
            Hashed cache key
        """
        # Create deterministic string representation of data
        data_str = str(sorted(data.items()))
        
        combined = f"{template_str}|{data_str}|{format_str}"
        return hashlib.sha256(combined.encode()).hexdigest()
    
    def get(
        self, 
        template_str: str, 
        data: Dict[str, Any], 
        format_str: str
    ) -> Optional[bytes]:
        """Get rendering result from cache.
        
        Args:
            template_str: Template content
            data: Template data/context
            format_str: Output format
            
        Returns:
            Cached bytes or None if not in cache or expired
        """
        import time
        
        key = self._generate_key(template_str, data, format_str)
        
        with self._lock:
            if key in self.cache:
                cached_bytes, timestamp = self.cache[key]
                
                # Check if expired
                if time.time() - timestamp < self.ttl_seconds:
                    self.hits += 1
                    return cached_bytes
                else:
                    # Remove expired entry
                    del self.cache[key]
            
            self.misses += 1
            return None
    
    def set(
        self, 
        template_str: str, 
        data: Dict[str, Any], 
        format_str: str, 
        rendered_bytes: bytes
    ) -> None:
        """Store rendering result in cache.
        
        Args:
            template_str: Template content
            data: Template data/context
            format_str: Output format
            rendered_bytes: Rendered document bytes
        """
        import time
        
        key = self._generate_key(template_str, data, format_str)
        
        with self._lock:
            # LRU eviction
            if len(self.cache) >= self.max_size and key not in self.cache:
                oldest_key = next(iter(self.cache))
                del self.cache[oldest_key]
            
            self.cache[key] = (rendered_bytes, time.time())
    
    def clear(self) -> None:
        """Clear all cached results."""
        with self._lock:
            self.cache.clear()
            self.hits = 0
            self.misses = 0
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics.
        
        Returns:
            Dictionary with cache stats
        """
        total = self.hits + self.misses
        hit_rate = (self.hits / total * 100) if total > 0 else 0
        
        with self._lock:
            return {
                "hits": self.hits,
                "misses": self.misses,
                "hit_rate": f"{hit_rate:.1f}%",
                "size": len(self.cache),
                "max_size": self.max_size,
                "ttl_seconds": self.ttl_seconds,
            }


# Global cache instances
template_cache = TemplateCache(max_size=1000)
rendering_cache = RenderingResultCache(max_size=500, ttl_seconds=3600)


def get_template_cache() -> TemplateCache:
    """Get global template cache instance."""
    return template_cache


def get_rendering_cache() -> RenderingResultCache:
    """Get global rendering result cache instance."""
    return rendering_cache
