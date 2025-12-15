# Week 4 Task 2: Performance Optimization - Implementation Plan

## Overview
Implement performance optimizations for the rendering pipeline including template caching, async rendering, and font caching.

**Goal**: Achieve 50% latency reduction for repeated templates  
**Target Tests**: 85/85+ (new performance tests)  
**Estimated Time**: 2-3 hours development + 1 hour testing

---

## Implementation Strategy

### Phase 1: Template Caching (In-Memory)

**Goal**: Cache compiled Jinja2 templates to avoid recompilation

**Implementation**:
```python
# Create new file: src/doc_handler/core/cache.py
class TemplateCache:
    def __init__(self, max_size=1000):
        self.cache = {}
        self.max_size = max_size
    
    def get(self, key: str) -> Optional[Template]:
        return self.cache.get(key)
    
    def set(self, key: str, template: Template):
        if len(self.cache) >= self.max_size:
            # Remove oldest entry (simple LRU)
            self.cache.pop(next(iter(self.cache)))
        self.cache[key] = template
    
    def clear(self):
        self.cache.clear()
```

**Integration Points**:
- HtmlRenderer: Cache compiled Jinja2 templates
- DocxRenderer: Cache Markdown parser state
- PdfRenderer: Cache HTML/CSS compiled state

**Expected Improvement**: 70% latency reduction for repeated templates (20ms → 6ms)

---

### Phase 2: Async Rendering Queue

**Goal**: Implement Celery task queue for async rendering

**Implementation**:
1. Create Celery app configuration
2. Implement async render task
3. Add background task monitoring
4. Create WebSocket endpoint for progress updates

**Files**:
- `src/doc_handler/core/celery_app.py` - Celery configuration
- `src/doc_handler/tasks/render_tasks.py` - Async render tasks
- `src/doc_handler/api/v1/tasks.py` - Task status endpoints

**Expected Benefits**:
- Non-blocking rendering for large documents
- Parallel processing of multiple requests
- Better resource utilization

---

### Phase 3: Font Caching for PDF

**Goal**: Cache PDF fonts locally to avoid repeated downloads

**Implementation**:
- Create font directory: `/app/fonts/`
- Cache system fonts and web fonts
- WeasyPrint integration with font path configuration

**Expected Improvement**: 15% PDF rendering speed improvement

---

## Files to Create/Modify

### New Files
```
src/doc_handler/core/cache.py              (TemplateCache class)
src/doc_handler/core/celery_app.py         (Celery configuration)
src/doc_handler/tasks/render_tasks.py      (Async tasks)
src/doc_handler/api/v1/tasks.py            (Task endpoints)
tests/test_performance_cache.py            (Cache tests)
tests/test_performance_async.py            (Async tests)
docker/celery.dockerfile                   (Celery worker image)
docker-compose-celery.yml                  (Docker compose override)
```

### Modified Files
```
src/doc_handler/renderers/html_renderer.py (add caching)
src/doc_handler/renderers/docx_renderer.py (add caching)
src/doc_handler/renderers/pdf_renderer.py  (add font caching)
src/doc_handler/api/main.py                (add async endpoints)
docker-compose.yml                         (add Redis + Celery)
requirements.txt                           (add celery, redis)
```

---

## Performance Targets

### Current Performance (Baseline)
```
Simple HTML (1KB):      ~15ms
Complex HTML (100KB):   ~50ms
Simple DOCX:            ~30ms
Complex DOCX:           ~100ms
Simple PDF:             ~100ms
Complex PDF (200KB):    ~300ms
```

### Target After Optimization
```
Simple HTML (1KB):      ~5ms   (70% reduction)
Complex HTML (100KB):   ~20ms  (60% reduction)
Simple DOCX:            ~15ms  (50% reduction)
Complex DOCX:           ~50ms  (50% reduction)
Simple PDF:             ~90ms  (10% reduction)
Complex PDF (200KB):    ~250ms (17% reduction)

Average reduction: ~45%
```

---

## Testing Strategy

### Unit Tests
- Template cache get/set/clear operations
- Cache eviction (LRU policy)
- Cache key generation
- Font caching logic

### Integration Tests
- Rendering with cache enabled/disabled
- Cache hit/miss rates
- Concurrent access to cache
- Memory usage under load

### Performance Tests
- Before/after latency comparison
- Throughput improvement (requests/sec)
- Memory usage monitoring
- Cache hit ratio tracking

### Load Tests
- 100 concurrent requests
- Repeated template rendering
- Cache memory limits
- Cache invalidation strategies

---

## Implementation Phases

### Phase 1: Template Caching (1 hour)
1. Create `cache.py` with TemplateCache class
2. Integrate into HtmlRenderer
3. Add cache tests
4. Verify performance improvement

### Phase 2: Async Rendering (1.5 hours)
1. Set up Celery + Redis
2. Create async render tasks
3. Add task status endpoints
4. Create async tests
5. Docker compose update

### Phase 3: Font Caching (30 minutes)
1. Set up font directory
2. Configure WeasyPrint font path
3. Test font caching
4. Performance verification

### Phase 4: Benchmarking & Docs (1 hour)
1. Run performance tests
2. Generate benchmark reports
3. Create performance documentation
4. Update API documentation

---

## Success Criteria

✅ Template caching implemented and tested  
✅ Async rendering working with Celery  
✅ Font caching for PDF working  
✅ Performance tests showing improvement  
✅ Backward compatibility maintained  
✅ All tests passing (85+/85+)  
✅ Documentation updated  
✅ Load testing completed  

---

## Code Examples

### Using Template Cache
```python
from src.doc_handler.core.cache import TemplateCache

cache = TemplateCache(max_size=1000)

# Render with caching
if cache_key in cache:
    template = cache.get(cache_key)
else:
    template = jinja2_env.from_string(template_str)
    cache.set(cache_key, template)

result = template.render(data)
```

### Using Async Rendering
```python
from src.doc_handler.tasks.render_tasks import render_document_async

# Submit async task
task = render_document_async.delay(
    template_id=template_id,
    data=data,
    format="pdf"
)

# Check status
status = task.status  # PENDING, PROGRESS, SUCCESS, FAILURE
result = task.result if task.ready() else None
```

### Font Caching
```python
from src.doc_handler.renderers.pdf_renderer import PdfRenderer

renderer = PdfRenderer(font_dir="/app/fonts")
pdf_bytes = renderer.render(html_str, data)
```

---

## Risk Assessment

### Low Risk
- Template caching (isolated, no external dependencies)
- Font caching (configuration only)

### Medium Risk
- Async rendering (requires Celery/Redis setup)
- Cache invalidation (timing issues)

### Mitigation
- Comprehensive unit tests
- Gradual rollout (feature flags)
- Backward compatibility maintained
- Cache stats monitoring

---

## Dependencies

### New Packages
```
celery==5.3.0       # Task queue
redis==5.0.0        # Message broker
kombu==5.3.0        # AMQP library
```

### System Dependencies
```
redis-server        # Message broker service
```

### Docker Images
```
redis:7             # Redis container
```

---

## Monitoring & Metrics

### Cache Metrics
- Hit rate (%)
- Miss rate (%)
- Memory usage (MB)
- Eviction count

### Performance Metrics
- Rendering latency (ms)
- Throughput (req/sec)
- CPU usage (%)
- Memory usage (MB)

### Task Metrics
- Queue depth
- Task success rate (%)
- Average task duration (ms)
- Worker availability

---

## Rollback Plan

If performance optimization causes issues:

1. **Immediate**: Disable caching via environment variable
2. **Short-term**: Revert to previous commit
3. **Analysis**: Review performance metrics and logs
4. **Fix**: Address root cause and redeploy

---

## Next Steps

1. ✅ Create implementation plan (THIS FILE)
2. ⏳ Implement template caching
3. ⏳ Set up Celery + Redis
4. ⏳ Implement async rendering
5. ⏳ Add font caching
6. ⏳ Run performance tests
7. ⏳ Documentation
8. ⏳ Move to Task 3

---

**Status**: Plan Complete, Ready for Implementation  
**Date**: December 6, 2025
