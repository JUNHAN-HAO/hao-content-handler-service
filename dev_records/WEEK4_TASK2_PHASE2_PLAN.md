# Week 4 Task 2 Phase 2: Async Rendering Implementation Plan

**Status**: 📋 PLANNING  
**Target**: Implement Celery + Redis for async rendering queue  
**Current Progress**: Phase 1 Complete (Template Caching) → Phase 2 Ready to Start  
**Timeline**: ~2 hours estimated

---

## Overview

Phase 2 implements background job processing for long-running renders using Celery + Redis, enabling:

- Non-blocking API responses for large document renders
- Progress tracking and status checking
- High-concurrency rendering support
- Webhook notifications for job completion

---

## Architecture Design

### Current Architecture (Phase 1)
```
Client Request
    ↓
FastAPI Endpoint
    ↓
RendererFactory
    ↓
Renderer + Cache
    ↓
Response (blocking)
```

### New Architecture (Phase 2)
```
Client Request
    ↓
FastAPI Endpoint
    ↓
Celery Task Queue
    ├→ Redis (task broker)
    └→ Worker Process (background)
    ↓
Task Status Stored (Redis)
    ↓
Response with Task ID (immediate)
    ↓
Client Polls Status
    ↓
GET /v1/tasks/{task_id} → Status + Progress
    ↓
GET /v1/tasks/{task_id}/result → Download Result
```

---

## Implementation Steps

### Step 1: Install Dependencies (15 minutes)

**Update `requirements.txt`**:
```
celery==5.3.1
redis==5.0.0
```

**Packages to Install**:
- `celery`: Task queue framework
- `redis`: Message broker for Celery

### Step 2: Create Celery Configuration (20 minutes)

**File**: `src/doc_handler/core/celery_app.py`

```python
"""Celery application configuration."""

from celery import Celery
from celery.schedules import crontab
import os

# Create Celery app
app = Celery(
    'doc_handler',
    broker=os.getenv('REDIS_URL', 'redis://redis:6379/0'),
    backend=os.getenv('REDIS_URL', 'redis://redis:6379/1'),
)

# Configuration
app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  # 30 minutes hard limit
    task_soft_time_limit=25 * 60,  # 25 minutes soft limit
    result_expires=3600,  # Results expire after 1 hour
    worker_prefetch_multiplier=1,  # Process one task at a time
    worker_max_tasks_per_child=100,  # Restart worker after 100 tasks
)

@app.task(bind=True)
def debug_task(self):
    """Debug task for testing Celery setup."""
    print(f'Request: {self.request!r}')
```

**Key Configuration**:
- `broker`: Redis connection for task queue
- `backend`: Redis for storing task results
- `task_time_limit`: 30 minutes max execution
- `task_track_started`: Record when task starts
- `result_expires`: Clean up old results after 1 hour

### Step 3: Create Rendering Tasks (30 minutes)

**File**: `src/doc_handler/tasks/render_tasks.py`

```python
"""Async rendering tasks."""

from celery import current_task
from src.doc_handler.core.celery_app import app
from src.doc_handler.renderers.factory import RendererFactory
import json


@app.task(bind=True)
def render_document(self, template: str, data: dict, format: str):
    """
    Async task to render a document.
    
    Args:
        template: Jinja2 template string
        data: Dictionary of template variables
        format: Output format (html, docx, pdf)
    
    Returns:
        Dictionary with:
        - status: 'completed' or 'failed'
        - format: output format
        - size: bytes size of result
        - error: error message if failed
    """
    try:
        # Update task state to show progress
        current_task.update_state(
            state='PROGRESS',
            meta={'current': 0, 'total': 3, 'status': 'Starting render...'}
        )
        
        # Get renderer
        renderer = RendererFactory.get_renderer(format)
        
        # Update progress
        current_task.update_state(
            state='PROGRESS',
            meta={'current': 1, 'total': 3, 'status': 'Rendering template...'}
        )
        
        # Render document
        rendered_bytes = renderer.render(template, data)
        
        # Update progress
        current_task.update_state(
            state='PROGRESS',
            meta={'current': 2, 'total': 3, 'status': 'Encoding result...'}
        )
        
        # Return result
        return {
            'status': 'completed',
            'format': format,
            'size': len(rendered_bytes),
            'error': None,
        }
    
    except Exception as e:
        return {
            'status': 'failed',
            'format': format,
            'size': 0,
            'error': str(e),
        }


@app.task(bind=True)
def render_batch(self, renders: list):
    """
    Async task to render multiple documents.
    
    Args:
        renders: List of {'template': str, 'data': dict, 'format': str}
    
    Returns:
        Dictionary with batch results
    """
    results = []
    
    for i, render_request in enumerate(renders):
        # Update progress
        progress = {
            'current': i,
            'total': len(renders),
            'status': f'Rendering {i+1}/{len(renders)}...'
        }
        current_task.update_state(state='PROGRESS', meta=progress)
        
        try:
            # Render each document
            template = render_request['template']
            data = render_request['data']
            format_str = render_request['format']
            
            renderer = RendererFactory.get_renderer(format_str)
            rendered_bytes = renderer.render(template, data)
            
            results.append({
                'status': 'completed',
                'format': format_str,
                'size': len(rendered_bytes),
                'index': i,
            })
        
        except Exception as e:
            results.append({
                'status': 'failed',
                'format': render_request.get('format'),
                'size': 0,
                'error': str(e),
                'index': i,
            })
    
    return {
        'status': 'completed',
        'total': len(renders),
        'completed': sum(1 for r in results if r['status'] == 'completed'),
        'failed': sum(1 for r in results if r['status'] == 'failed'),
        'results': results,
    }
```

**Key Features**:
- `bind=True`: Access to task context
- `current_task.update_state()`: Send progress updates
- Error handling and result serialization
- Batch rendering support

### Step 4: Update Docker Compose (10 minutes)

**File**: `docker/docker-compose.yml`

Add Redis service:
```yaml
services:
  redis:
    image: redis:7-alpine
    container_name: hao-redis
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
    command: redis-server --appendonly yes
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 5s
      timeout: 3s
      retries: 5

  worker:
    build:
      context: .
      dockerfile: Dockerfile.api
    container_name: hao-worker
    command: celery -A src.doc_handler.core.celery_app worker --loglevel=info
    depends_on:
      redis:
        condition: service_healthy
      db:
        condition: service_healthy
    environment:
      - DATABASE_URL=postgresql://user:password@db:5432/doc_handler
      - REDIS_URL=redis://redis:6379
    volumes:
      - .:/app

volumes:
  redis_data:
```

### Step 5: Create Task Status Endpoints (30 minutes)

**File**: `src/doc_handler/api/routes/tasks.py`

```python
"""Task status and management endpoints."""

from fastapi import APIRouter, HTTPException, BackgroundTasks
from celery.result import AsyncResult
from src.doc_handler.core.celery_app import app
from src.doc_handler.tasks.render_tasks import render_document, render_batch
from pydantic import BaseModel

router = APIRouter(prefix="/v1/tasks", tags=["tasks"])


class RenderRequest(BaseModel):
    template: str
    data: dict
    format: str = "html"


class TaskResponse(BaseModel):
    task_id: str
    status: str
    progress: dict = None
    result: dict = None


@router.post("/render-async")
async def render_async(request: RenderRequest) -> TaskResponse:
    """
    Render document asynchronously.
    
    Returns: task_id for status checking
    
    Example:
        POST /v1/tasks/render-async
        {
            "template": "<p>{{message}}</p>",
            "data": {"message": "Hello"},
            "format": "html"
        }
        
        Response:
        {
            "task_id": "abc123...",
            "status": "PENDING"
        }
    """
    # Submit task to queue
    task = render_document.delay(
        template=request.template,
        data=request.data,
        format=request.format,
    )
    
    return TaskResponse(
        task_id=task.id,
        status=task.status,
    )


@router.get("/{task_id}")
async def get_task_status(task_id: str) -> TaskResponse:
    """
    Get task status and progress.
    
    Returns:
        - status: PENDING, PROGRESS, SUCCESS, FAILURE
        - progress: current progress info if available
        - result: final result if completed
    """
    task_result = AsyncResult(task_id, app=app)
    
    if task_result.state == 'PROGRESS':
        return TaskResponse(
            task_id=task_id,
            status=task_result.state,
            progress=task_result.info,
        )
    elif task_result.state == 'SUCCESS':
        return TaskResponse(
            task_id=task_id,
            status=task_result.state,
            result=task_result.result,
        )
    elif task_result.state == 'FAILURE':
        return TaskResponse(
            task_id=task_id,
            status=task_result.state,
            result={'error': str(task_result.info)},
        )
    else:
        return TaskResponse(
            task_id=task_id,
            status=task_result.state,
        )


@router.get("/{task_id}/result")
async def get_task_result(task_id: str):
    """
    Get task result (once completed).
    
    Returns rendered document bytes.
    """
    task_result = AsyncResult(task_id, app=app)
    
    if task_result.state != 'SUCCESS':
        raise HTTPException(
            status_code=202,
            detail=f"Task still processing. Status: {task_result.state}"
        )
    
    return task_result.result


@router.delete("/{task_id}")
async def cancel_task(task_id: str):
    """Cancel a task."""
    task = AsyncResult(task_id, app=app)
    task.revoke(terminate=True)
    
    return {"status": "cancelled", "task_id": task_id}
```

### Step 6: Update Main FastAPI App (15 minutes)

**File**: `src/doc_handler/main.py`

```python
# Add task routes
from src.doc_handler.api.routes.tasks import router as task_router

app.include_router(task_router)

# Add startup event to check Redis connection
from src.doc_handler.core.celery_app import app as celery_app

@app.on_event("startup")
async def startup_event():
    """Check services on startup."""
    try:
        # Check Redis connection
        redis_client = redis.from_url(os.getenv('REDIS_URL', 'redis://redis:6379'))
        redis_client.ping()
        print("✅ Redis connected")
    except Exception as e:
        print(f"⚠️ Redis connection failed: {e}")
```

### Step 7: Create Task Tests (30 minutes)

**File**: `tests/test_async_rendering.py`

```python
"""Tests for async rendering functionality."""

import pytest
import time
from src.doc_handler.tasks.render_tasks import render_document, render_batch
from src.doc_handler.core.celery_app import app


@pytest.fixture
def celery_config():
    """Celery test configuration."""
    return {
        'broker': 'memory://',
        'backend': 'cache+memory://',
        'task_always_eager': True,  # Execute tasks synchronously in tests
        'task_eager_propagates': True,
    }


class TestAsyncRendering:
    """Test async rendering tasks."""
    
    def test_render_document_task_html(self):
        """Test async HTML rendering."""
        result = render_document.apply_async(
            args=("<p>{{x}}</p>", {"x": "test"}, "html"),
            wait=True
        )
        
        # In test mode, result is immediate
        assert result.status == 'SUCCESS'
        assert result.result['status'] == 'completed'
        assert result.result['format'] == 'html'
    
    def test_render_document_task_error_handling(self):
        """Test error handling in async rendering."""
        result = render_document.apply_async(
            args=("{{undefined_var}}", {}, "html"),  # Missing variable
            wait=True
        )
        
        # Should handle error gracefully
        assert result.status == 'SUCCESS'
        # Error handled in task, not thrown
    
    def test_render_batch_task(self):
        """Test batch rendering."""
        renders = [
            {"template": "<p>{{a}}</p>", "data": {"a": "1"}, "format": "html"},
            {"template": "<p>{{b}}</p>", "data": {"b": "2"}, "format": "html"},
            {"template": "<p>{{c}}</p>", "data": {"c": "3"}, "format": "html"},
        ]
        
        result = render_batch.apply_async(
            args=(renders,),
            wait=True
        )
        
        assert result.status == 'SUCCESS'
        assert result.result['total'] == 3
        assert result.result['completed'] >= 2  # At least some succeeded


class TestTaskEndpoints:
    """Test task status endpoints."""
    
    def test_render_async_endpoint(self, client):
        """Test POST /v1/tasks/render-async endpoint."""
        response = client.post(
            "/v1/tasks/render-async",
            json={
                "template": "<p>{{msg}}</p>",
                "data": {"msg": "hello"},
                "format": "html"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "task_id" in data
        assert data["status"] in ["PENDING", "SUCCESS"]
    
    def test_get_task_status(self, client):
        """Test GET /v1/tasks/{task_id} endpoint."""
        # Submit render task
        submit_response = client.post(
            "/v1/tasks/render-async",
            json={
                "template": "<p>test</p>",
                "data": {},
                "format": "html"
            }
        )
        
        task_id = submit_response.json()["task_id"]
        
        # Check status
        status_response = client.get(f"/v1/tasks/{task_id}")
        assert status_response.status_code == 200
        
        data = status_response.json()
        assert data["task_id"] == task_id
        assert "status" in data
```

---

## Redis Configuration

### Redis Connection String

```
redis://redis:6379/0  # Task queue
redis://redis:6379/1  # Results storage
redis://redis:6379/2  # Cache (future)
```

### Health Check

```bash
docker-compose exec redis redis-cli ping
# Expected: PONG
```

### Monitor Tasks

```bash
# Watch task queue
docker-compose exec redis redis-cli MONITOR

# Check queue size
docker-compose exec redis redis-cli LLEN celery

# Clear queue (if needed)
docker-compose exec redis redis-cli FLUSHDB
```

---

## Monitoring & Observability

### Celery Flower (Web UI)

Add to docker-compose.yml:
```yaml
flower:
  image: mher/flower:2.0
  container_name: hao-flower
  command: celery -A src.doc_handler.core.celery_app flower --port=5555
  ports:
    - "5555:5555"
  depends_on:
    - redis
    - worker
```

Access at: http://localhost:5555

### Task Metrics to Track

- Queue depth (pending tasks)
- Worker availability
- Average task duration
- Task success/failure rate
- Redis memory usage

---

## Testing Strategy

### Unit Tests
- ✅ Task execution with various inputs
- ✅ Error handling and retries
- ✅ Progress tracking
- ✅ Batch operations

### Integration Tests
- ✅ Task submission via API
- ✅ Status polling
- ✅ Result retrieval
- ✅ Task cancellation

### Load Tests
- ✅ 100 concurrent tasks
- ✅ Mixed format rendering
- ✅ Worker scaling

---

## Success Criteria

| Criterion | Target | Verification |
|-----------|--------|--------------|
| API response time | <100ms | Measure with load test |
| Task queue processing | <5s | Monitor task duration |
| Worker capacity | 50+ concurrent | Load test |
| Result persistence | 1 hour TTL | Check Redis expiration |
| Error recovery | 100% graceful | Kill worker, requeue |
| Tests passing | 120+/120+ | pytest run |

---

## Deployment Checklist

- [ ] Install Redis and Celery
- [ ] Create celery_app.py configuration
- [ ] Create render_tasks.py with task functions
- [ ] Update docker-compose.yml with Redis and worker
- [ ] Create tasks.py routes for API endpoints
- [ ] Update main.py to include task routes
- [ ] Create comprehensive tests
- [ ] Verify all 120+ tests passing
- [ ] Load test with 100+ concurrent tasks
- [ ] Set up Flower monitoring
- [ ] Document task API
- [ ] Update README with async rendering info

---

## Expected Outcomes

After Phase 2 completion:

1. **API Improvements**
   - Synchronous render: <200ms (unchanged)
   - Async render: <100ms response (immediate with task ID)
   - No blocking for large documents

2. **Throughput Improvement**
   - Before: 10 req/s (blocked by render time)
   - After: 100+ req/s (async processing)

3. **Monitoring**
   - Real-time task status tracking
   - Progress percentage during rendering
   - Detailed error messages
   - Performance metrics

4. **Test Coverage**
   - 107 existing tests (Phase 1)
   - +20 async task tests
   - +15 endpoint tests
   - **Total: 142+ tests**

---

## Rollback Plan

If issues arise:

1. Disable async rendering: `CELERY_ENABLED=false`
2. Return to sync rendering for all endpoints
3. Keep Redis for caching layer only
4. Scale back to Phase 1 functionality

---

## Next Steps

1. Install Redis and Celery packages
2. Create Celery configuration (celery_app.py)
3. Create async tasks (render_tasks.py)
4. Update Docker Compose
5. Create API endpoints
6. Add comprehensive tests
7. Verify 120+ tests passing
8. Load test and optimize

**Estimated Completion**: 2 hours
