"""Font caching system for WeasyPrint PDF rendering optimization.

This module implements a font cache that pre-loads and indexes fonts for faster
PDF rendering. Fonts are cached in memory and indexed for quick lookup, reducing
font loading time during PDF generation.
"""

import os
import logging
from pathlib import Path
from typing import Dict, List, Optional, Set
from dataclasses import dataclass, field
from threading import Lock

logger = logging.getLogger(__name__)


@dataclass
class FontInfo:
    """Information about a cached font file."""
    path: str
    name: str
    family: str
    style: str  # 'normal', 'italic', 'bold', 'bold-italic'
    size: int
    loaded: bool = False
    error: Optional[str] = None


@dataclass
class FontCacheStats:
    """Statistics about font cache performance."""
    total_fonts: int = 0
    loaded_fonts: int = 0
    failed_fonts: int = 0
    total_lookups: int = 0
    cache_hits: int = 0
    cache_misses: int = 0
    
    @property
    def hit_ratio(self) -> float:
        """Calculate cache hit ratio."""
        if self.total_lookups == 0:
            return 0.0
        return self.cache_hits / self.total_lookups
    
    @property
    def hit_percentage(self) -> str:
        """Get hit ratio as percentage string."""
        return f"{self.hit_ratio * 100:.1f}%"


class FontCache:
    """Thread-safe font cache for PDF rendering optimization.
    
    Scans system font directories, loads fonts, and provides quick lookup
    capabilities for WeasyPrint font resolution.
    """
    
    # Default system font directories
    DEFAULT_FONT_DIRS = [
        "/usr/share/fonts",
        "/usr/local/share/fonts",
        "~/.fonts",
        "/etc/fonts/fonts.conf",
    ]
    
    # Supported font extensions
    FONT_EXTENSIONS = {'.ttf', '.otf', '.woff', '.woff2'}
    
    # Common font family mappings
    FONT_FAMILY_MAP = {
        'arial': ['Arial', 'Liberation Sans'],
        'times': ['Times New Roman', 'Liberation Serif'],
        'courier': ['Courier New', 'Liberation Mono'],
        'helvetica': ['Helvetica', 'Arial', 'Liberation Sans'],
        'verdana': ['Verdana', 'Geneva', 'sans-serif'],
    }
    
    def __init__(self, enable_preload: bool = True, font_dirs: Optional[List[str]] = None):
        """Initialize font cache.
        
        Args:
            enable_preload: Whether to preload fonts on initialization
            font_dirs: Custom font directories to scan (uses defaults if None)
        """
        self._lock = Lock()
        self._fonts: Dict[str, FontInfo] = {}
        self._font_family_index: Dict[str, List[str]] = {}
        self._font_path_index: Dict[str, str] = {}  # path -> font_name
        self._stats = FontCacheStats()
        self._enabled = True
        
        # Set font directories
        self.font_dirs = font_dirs or self._expand_default_dirs()
        
        logger.info(f"FontCache initialized with directories: {self.font_dirs}")
        
        # Preload fonts if requested
        if enable_preload:
            self.preload_fonts()
    
    def _expand_default_dirs(self) -> List[str]:
        """Expand default font directories (handle ~ in paths)."""
        expanded = []
        for dir_path in self.DEFAULT_FONT_DIRS:
            expanded_path = os.path.expanduser(dir_path)
            if os.path.exists(expanded_path):
                expanded.append(expanded_path)
        return expanded
    
    def preload_fonts(self) -> None:
        """Preload all available fonts from configured directories."""
        with self._lock:
            if not self._enabled:
                return
            
            logger.info("Starting font preload...")
            start_count = len(self._fonts)
            
            for font_dir in self.font_dirs:
                self._scan_directory(font_dir)
            
            new_fonts = len(self._fonts) - start_count
            logger.info(
                f"Font preload complete. Loaded {new_fonts} new fonts. "
                f"Total: {len(self._fonts)}"
            )
    
    def _scan_directory(self, directory: str, max_depth: int = 3, current_depth: int = 0) -> None:
        """Recursively scan directory for font files.
        
        Args:
            directory: Directory path to scan
            max_depth: Maximum recursion depth
            current_depth: Current recursion depth
        """
        if current_depth >= max_depth or not os.path.isdir(directory):
            return
        
        try:
            for entry in os.listdir(directory):
                try:
                    path = os.path.join(directory, entry)
                    
                    if os.path.isdir(path):
                        # Recursively scan subdirectories
                        self._scan_directory(path, max_depth, current_depth + 1)
                    elif os.path.isfile(path):
                        # Check if file is a font
                        ext = os.path.splitext(path)[1].lower()
                        if ext in self.FONT_EXTENSIONS:
                            self._register_font(path)
                except (OSError, IOError) as e:
                    logger.debug(f"Error processing {path}: {e}")
                    continue
        except (OSError, PermissionError) as e:
            logger.debug(f"Cannot scan directory {directory}: {e}")
    
    def _register_font(self, font_path: str) -> None:
        """Register a font file in the cache.
        
        Args:
            font_path: Path to font file
        """
        try:
            filename = os.path.basename(font_path)
            font_name = os.path.splitext(filename)[0]
            
            # Determine style and family from filename
            style = self._extract_style(font_name)
            family = self._extract_family(font_name)
            
            # Check if already registered
            if font_path in self._font_path_index:
                return
            
            # Create font info
            font_info = FontInfo(
                path=font_path,
                name=font_name,
                family=family,
                style=style,
                size=os.path.getsize(font_path),
                loaded=True,  # Assume loaded if file exists
            )
            
            # Register in caches
            self._fonts[font_name] = font_info
            self._font_path_index[font_path] = font_name
            
            # Index by family
            if family not in self._font_family_index:
                self._font_family_index[family] = []
            self._font_family_index[family].append(font_name)
            
            self._stats.total_fonts += 1
            self._stats.loaded_fonts += 1
            
        except Exception as e:
            logger.debug(f"Error registering font {font_path}: {e}")
            self._stats.failed_fonts += 1
    
    @staticmethod
    def _extract_style(font_name: str) -> str:
        """Extract font style from filename.
        
        Args:
            font_name: Font filename without extension
            
        Returns:
            Style: 'normal', 'italic', 'bold', or 'bold-italic'
        """
        name_lower = font_name.lower()
        
        # Be more specific about style detection (avoid 'b' matching other words)
        is_bold = 'bold' in name_lower
        is_italic = 'italic' in name_lower or 'oblique' in name_lower
        
        if is_bold and is_italic:
            return 'bold-italic'
        elif is_bold:
            return 'bold'
        elif is_italic:
            return 'italic'
        else:
            return 'normal'
    
    @staticmethod
    def _extract_family(font_name: str) -> str:
        """Extract font family from filename.
        
        Args:
            font_name: Font filename without extension
            
        Returns:
            Simplified family name
        """
        # Remove style indicators
        family = font_name.lower()
        for style_word in ['bold', 'italic', 'black', 'light', 'medium', 'regular', 'thin']:
            family = family.replace(style_word, '').replace('-', '')
        
        return family.strip() or font_name
    
    def get_font(self, family: str, style: str = 'normal') -> Optional[FontInfo]:
        """Get font by family and style.
        
        Args:
            family: Font family name
            style: Font style ('normal', 'italic', 'bold', 'bold-italic')
            
        Returns:
            FontInfo if found, None otherwise
        """
        with self._lock:
            self._stats.total_lookups += 1
            
            if not self._enabled:
                self._stats.cache_misses += 1
                return None
            
            # Try exact match
            family_lower = family.lower()
            
            # Check exact family match first
            if family_lower in self._font_family_index:
                fonts = self._font_family_index[family_lower]
                
                # Try to find exact style match
                for font_name in fonts:
                    if self._fonts[font_name].style == style:
                        self._stats.cache_hits += 1
                        return self._fonts[font_name]
                
                # Return first match if exact style not found
                if fonts:
                    self._stats.cache_hits += 1
                    return self._fonts[fonts[0]]
            
            # Try family mapping
            if family_lower in self.FONT_FAMILY_MAP:
                for mapped_family in self.FONT_FAMILY_MAP[family_lower]:
                    result = self.get_font(mapped_family, style)
                    if result:
                        return result
            
            self._stats.cache_misses += 1
            return None
    
    def get_all_fonts(self, family: Optional[str] = None) -> List[FontInfo]:
        """Get all fonts, optionally filtered by family.
        
        Args:
            family: Optional family name filter
            
        Returns:
            List of FontInfo objects
        """
        with self._lock:
            if family:
                family_lower = family.lower()
                if family_lower in self._font_family_index:
                    return [
                        self._fonts[name]
                        for name in self._font_family_index[family_lower]
                    ]
                return []
            else:
                return list(self._fonts.values())
    
    def get_families(self) -> Set[str]:
        """Get all available font families.
        
        Returns:
            Set of font family names
        """
        with self._lock:
            return set(self._font_family_index.keys())
    
    def clear(self) -> None:
        """Clear all cached fonts."""
        with self._lock:
            self._fonts.clear()
            self._font_family_index.clear()
            self._font_path_index.clear()
            logger.info("Font cache cleared")
    
    def disable(self) -> None:
        """Disable font caching."""
        with self._lock:
            self._enabled = False
            logger.info("Font cache disabled")
    
    def enable(self) -> None:
        """Enable font caching."""
        with self._lock:
            self._enabled = True
            logger.info("Font cache enabled")
    
    def is_enabled(self) -> bool:
        """Check if font caching is enabled."""
        with self._lock:
            return self._enabled
    
    def get_stats(self) -> FontCacheStats:
        """Get cache statistics.
        
        Returns:
            FontCacheStats object with current statistics
        """
        with self._lock:
            return FontCacheStats(
                total_fonts=self._stats.total_fonts,
                loaded_fonts=self._stats.loaded_fonts,
                failed_fonts=self._stats.failed_fonts,
                total_lookups=self._stats.total_lookups,
                cache_hits=self._stats.cache_hits,
                cache_misses=self._stats.cache_misses,
            )
    
    def reset_stats(self) -> None:
        """Reset cache statistics."""
        with self._lock:
            self._stats = FontCacheStats(
                total_fonts=self._stats.total_fonts,
                loaded_fonts=self._stats.loaded_fonts,
                failed_fonts=self._stats.failed_fonts,
            )
    
    def __len__(self) -> int:
        """Get total number of cached fonts."""
        with self._lock:
            return len(self._fonts)
    
    def __repr__(self) -> str:
        """String representation."""
        stats = self.get_stats()
        return (
            f"FontCache(fonts={stats.total_fonts}, "
            f"loaded={stats.loaded_fonts}, "
            f"hits={stats.cache_hits}/{stats.total_lookups})"
        )
