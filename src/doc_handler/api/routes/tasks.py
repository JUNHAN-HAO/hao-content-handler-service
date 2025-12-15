"""Task status and management endpoints."""

from fastapi import APIRouter, HTTPException
from celery.result import AsyncResult
from src.doc_handler.core.celery_app import app
from src.doc_handler.tasks.render_tasks import render_document, render_batch
from pydantic import BaseModel
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/tasks", tags=["tasks"])


class RenderRequest(BaseModel):
    """Request model for async rendering."""
    template: str
    data: dict
    format: str = "html"


class RenderBatchRequest(BaseModel):
    """Request model for batch rendering."""
    renders: list  # List of {'template': str, 'data': dict, 'format': str}


class TaskResponse(BaseModel):
    """Response model for task queries."""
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
    try:
        logger.info(f"Submitting async render task for format: {request.format}")
        
        # Submit task to queue
        task = render_document.delay(
            template=request.template,
            data=request.data,
            format=request.format,
        )
        
        logger.info(f"Task submitted with ID: {task.id}")
        
        return TaskResponse(
            task_id=task.id,
            status=task.status,
        )
    except Exception as e:
        logger.error(f"Failed to submit render task: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to submit render task: {str(e)}"
        )


@router.post("/render-batch-async")
async def render_batch_async(request: RenderBatchRequest) -> TaskResponse:
    """
    Render multiple documents asynchronously.
    
    Example:
        POST /v1/tasks/render-batch-async
        {
            "renders": [
                {"template": "<p>{{a}}</p>", "data": {"a": "1"}, "format": "html"},
                {"template": "<p>{{b}}</p>", "data": {"b": "2"}, "format": "html"}
            ]
        }
    """
    try:
        logger.info(f"Submitting batch render task for {len(request.renders)} items")
        
        task = render_batch.delay(request.renders)
        
        logger.info(f"Batch task submitted with ID: {task.id}")
        
        return TaskResponse(
            task_id=task.id,
            status=task.status,
        )
    except Exception as e:
        logger.error(f"Failed to submit batch task: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to submit batch task: {str(e)}"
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
    try:
        logger.debug(f"Checking status for task: {task_id}")
        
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
    except Exception as e:
        logger.error(f"Failed to get task status: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get task status: {str(e)}"
        )


@router.delete("/{task_id}")
async def cancel_task(task_id: str):
    """Cancel a task."""
    try:
        logger.info(f"Cancelling task: {task_id}")
        
        task = AsyncResult(task_id, app=app)
        task.revoke(terminate=True)
        
        return {"status": "cancelled", "task_id": task_id}
    except Exception as e:
        logger.error(f"Failed to cancel task: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to cancel task: {str(e)}"
        )
