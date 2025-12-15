"""Monitoring endpoints for cache and performance metrics."""

from fastapi import APIRouter, Depends
from src.doc_handler.core.dependencies import get_current_user
from src.doc_handler.renderers.pdf_renderer import PdfRenderer
from src.doc_handler.core.cache import TemplateCache, RenderingResultCache
from pydantic import BaseModel
from typing import Dict, Any

router = APIRouter(prefix="/v1/monitoring", tags=["monitoring"])


class CacheStats(BaseModel):
    """Cache statistics response."""
    font_cache: Dict[str, Any]
    template_cache: Dict[str, Any]
    result_cache: Dict[str, Any]


@router.get("/cache-stats", response_model=CacheStats)
async def get_cache_stats(current_user: str = Depends(get_current_user)):
    """Get cache statistics for all caching systems.
    
    Returns font cache, template cache, and result cache statistics.
    """
    # Get font cache stats
    font_stats = PdfRenderer.get_font_cache_stats()
    
    # Get template cache stats (from RendererFactory if available)
    template_stats = {
        "enabled": getattr(TemplateCache, "_instance", None) is not None,
        "message": "Template cache available"
    }
    
    # Get result cache stats
    result_stats = {
        "enabled": getattr(RenderingResultCache, "_instance", None) is not None,
        "message": "Result cache available"
    }
    
    return CacheStats(
        font_cache=font_stats,
        template_cache=template_stats,
        result_cache=result_stats,
    )


@router.post("/cache-stats/reset")
async def reset_cache_stats(current_user: str = Depends(get_current_user)):
    """Reset cache statistics (but keep cached data).
    
    Useful for benchmarking specific operations.
    """
    try:
        if PdfRenderer._font_cache:
            PdfRenderer._font_cache.reset_stats()
        
        return {
            "status": "success",
            "message": "Cache statistics reset"
        }
    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }


@router.get("/health")
async def health_check():
    """Health check endpoint for monitoring systems."""
    return {
        "status": "healthy",
        "services": {
            "api": "running",
            "pdf_rendering": "ready",
            "font_cache": "ready" if PdfRenderer._font_cache else "not_initialized",
        }
    }
