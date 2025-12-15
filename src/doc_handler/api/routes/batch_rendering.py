"""
Batch Rendering API Routes

Provides endpoints for batch document rendering with:
- POST /v1/render-batch - Submit batch rendering job
- GET /v1/render-batch/{batch_id} - Get batch status and progress
- GET /v1/render-batch/{batch_id}/results - Get completed batch results
- GET /v1/render-batch/{batch_id}/result/{task_id} - Get single task result
- DELETE /v1/render-batch/{batch_id} - Cancel batch job
"""

import logging
from typing import List, Optional, Dict, Any
from datetime import datetime

from fastapi import APIRouter, HTTPException, BackgroundTasks, Query
from fastapi.responses import StreamingResponse, FileResponse
from pydantic import BaseModel, Field

from src.doc_handler.services.batch_renderer import (
    BatchRenderService,
    BatchRenderReport,
)

logger = logging.getLogger(__name__)

# Initialize batch render service (singleton)
batch_service = BatchRenderService(max_concurrent_renders=5)

router = APIRouter(prefix="/v1", tags=["batch-rendering"])


# ============================================================================
# Request/Response Models
# ============================================================================


class RenderTaskRequest(BaseModel):
    """Request model for individual render task"""

    template_name: str = Field(..., description="Name of template to render")
    template_data: Dict[str, Any] = Field(..., description="Data for template")
    output_format: str = Field(
        default="pdf",
        description="Output format: pdf, docx, html",
    )


class BatchRenderRequest(BaseModel):
    """Request model for batch rendering"""

    tasks: List[RenderTaskRequest] = Field(
        ..., description="List of render tasks"
    )
    max_concurrent: Optional[int] = Field(
        default=5, description="Max concurrent renders"
    )


class TaskProgress(BaseModel):
    """Progress update for single task"""

    task_id: str
    status: str
    duration_ms: float
    error: Optional[str] = None


class BatchProgress(BaseModel):
    """Progress update for batch job"""

    batch_id: str
    status: str
    progress_percentage: float
    completed_tasks: int
    failed_tasks: int
    total_tasks: int
    total_duration_ms: float
    tasks: List[TaskProgress]


class BatchSubmitResponse(BaseModel):
    """Response when batch is submitted"""

    batch_id: str
    status: str
    total_tasks: int
    message: str


class BatchStatusResponse(BaseModel):
    """Response with batch status"""

    batch_id: str
    status: str
    progress_percentage: float
    completed_tasks: int
    failed_tasks: int
    total_tasks: int
    total_duration_ms: float
    success_rate: float


class TaskResultInfo(BaseModel):
    """Information about task result"""

    task_id: str
    template_name: str
    status: str
    duration_ms: float
    error: Optional[str] = None
    has_result: bool


class BatchResultsResponse(BaseModel):
    """Response with batch results"""

    batch_id: str
    status: str
    progress_percentage: float
    success_rate: float
    total_tasks: int
    completed_tasks: int
    failed_tasks: int
    total_duration_ms: float
    tasks: List[TaskResultInfo]


# ============================================================================
# Helper Functions
# ============================================================================


async def dummy_render_callback(
    template_name: str, template_data: Dict[str, Any], output_format: str
) -> bytes:
    """
    Dummy render callback - replace with actual rendering logic

    In production, this would call the actual renderer
    """
    # Simulate rendering time
    import asyncio

    await asyncio.sleep(0.1)

    # Return dummy PDF/DOCX content
    if output_format == "pdf":
        return b"%PDF-1.4\n%dummy pdf content"
    elif output_format == "docx":
        return b"PK\x03\x04\n%dummy docx content"
    else:
        return f"<html><body>{template_name}</body></html>".encode()


# ============================================================================
# Batch Rendering Endpoints
# ============================================================================


@router.post(
    "/render-batch",
    response_model=BatchSubmitResponse,
    summary="Submit batch rendering job",
    description="Submit multiple documents for concurrent rendering",
)
async def submit_batch_render(request: BatchRenderRequest) -> BatchSubmitResponse:
    """
    Submit a batch rendering job

    Returns immediately with batch ID. Use GET endpoint to check progress.

    Args:
        request: Batch render request with list of tasks

    Returns:
        BatchSubmitResponse with batch ID and job status
    """
    try:
        # Convert request tasks to service format
        tasks = [
            {
                "template_name": task.template_name,
                "template_data": task.template_data,
                "output_format": task.output_format,
            }
            for task in request.tasks
        ]

        # Create batch job (async, non-blocking)
        job = await batch_service.create_batch_job(
            tasks=tasks,
            render_callback=dummy_render_callback,
            progress_callback=None,
        )

        return BatchSubmitResponse(
            batch_id=job.batch_id,
            status=job.status.value,
            total_tasks=job.total_tasks,
            message=f"Batch job submitted with {job.total_tasks} tasks",
        )

    except Exception as e:
        logger.error(f"Batch submission failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get(
    "/render-batch/{batch_id}",
    response_model=BatchStatusResponse,
    summary="Get batch status and progress",
    description="Check status and progress of a batch rendering job",
)
async def get_batch_status(batch_id: str) -> BatchStatusResponse:
    """
    Get batch rendering status and progress

    Args:
        batch_id: ID of batch job

    Returns:
        BatchStatusResponse with current progress and metrics
    """
    job = await batch_service.get_batch_status(batch_id)

    if not job:
        raise HTTPException(status_code=404, detail=f"Batch {batch_id} not found")

    return BatchStatusResponse(
        batch_id=job.batch_id,
        status=job.status.value,
        progress_percentage=job.progress_percentage,
        completed_tasks=job.completed_tasks,
        failed_tasks=job.failed_tasks,
        total_tasks=job.total_tasks,
        total_duration_ms=job.total_duration_ms,
        success_rate=job.success_rate,
    )


@router.get(
    "/render-batch/{batch_id}/results",
    response_model=BatchResultsResponse,
    summary="Get batch results",
    description="Get detailed results for all tasks in a batch",
)
async def get_batch_results(batch_id: str) -> BatchResultsResponse:
    """
    Get batch rendering results

    Args:
        batch_id: ID of batch job

    Returns:
        BatchResultsResponse with results for each task
    """
    results = await batch_service.get_batch_results(batch_id)

    if not results:
        raise HTTPException(status_code=404, detail=f"Batch {batch_id} not found")

    # Convert to response model
    tasks = [TaskResultInfo(**task) for task in results["tasks"]]

    return BatchResultsResponse(
        batch_id=results["batch_id"],
        status=results["status"],
        progress_percentage=results["progress_percentage"],
        success_rate=results["success_rate"],
        total_tasks=results["total_tasks"],
        completed_tasks=results["completed_tasks"],
        failed_tasks=results["failed_tasks"],
        total_duration_ms=results["total_duration_ms"],
        tasks=tasks,
    )


@router.get(
    "/render-batch/{batch_id}/result/{task_id}",
    summary="Get single task result",
    description="Download result file for a specific task",
)
async def get_task_result(batch_id: str, task_id: str):
    """
    Get rendered document for single task

    Args:
        batch_id: ID of batch job
        task_id: ID of specific task

    Returns:
        File download with rendered document
    """
    job = await batch_service.get_batch_status(batch_id)

    if not job:
        raise HTTPException(status_code=404, detail=f"Batch {batch_id} not found")

    # Find task
    task = None
    for t in job.tasks:
        if t.task_id == task_id:
            task = t
            break

    if not task:
        raise HTTPException(
            status_code=404, detail=f"Task {task_id} not found in batch"
        )

    if task.status.value != "completed":
        raise HTTPException(
            status_code=400,
            detail=f"Task status is {task.status.value}, not completed",
        )

    if not task.result:
        raise HTTPException(status_code=404, detail="Task result not available")

    # Determine MIME type
    mime_types = {
        "pdf": "application/pdf",
        "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "html": "text/html",
    }

    mime_type = mime_types.get(task.output_format, "application/octet-stream")
    filename = f"{task_id}.{task.output_format}"

    return StreamingResponse(
        iter([task.result]),
        media_type=mime_type,
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@router.get(
    "/render-batch/{batch_id}/report",
    summary="Get batch report",
    description="Get text or JSON report of batch execution",
)
async def get_batch_report(
    batch_id: str, format: str = Query("json", regex="^(json|text|csv)$")
):
    """
    Get batch execution report

    Args:
        batch_id: ID of batch job
        format: Report format (json, text, or csv)

    Returns:
        Report in requested format
    """
    job = await batch_service.get_batch_status(batch_id)

    if not job:
        raise HTTPException(status_code=404, detail=f"Batch {batch_id} not found")

    if format == "json":
        report = BatchRenderReport.generate_detailed_report(job)
        return report

    elif format == "text":
        report = BatchRenderReport.generate_summary(job)
        return {"report": report}

    elif format == "csv":
        report = BatchRenderReport.generate_csv_report(job)
        return {
            "csv": report,
            "filename": f"batch_{batch_id}_report.csv",
        }


@router.delete(
    "/render-batch/{batch_id}",
    summary="Cancel batch job",
    description="Cancel a batch rendering job",
)
async def cancel_batch(batch_id: str):
    """
    Cancel batch rendering job

    Args:
        batch_id: ID of batch job to cancel

    Returns:
        Confirmation of cancellation
    """
    success = await batch_service.cancel_batch(batch_id)

    if not success:
        raise HTTPException(status_code=404, detail=f"Batch {batch_id} not found")

    return {
        "batch_id": batch_id,
        "status": "cancelled",
        "message": "Batch job cancelled",
    }


@router.get(
    "/render-batch/active",
    summary="Get active batches",
    description="List all currently running batch jobs",
)
async def get_active_batches():
    """
    Get all active batch jobs

    Returns:
        List of active batch jobs with their status
    """
    batches = batch_service.get_active_batches()
    return {
        "active_batches": len(batches),
        "batches": batches,
    }


@router.get(
    "/render-batch/completed",
    summary="Get completed batches",
    description="List all completed batch jobs",
)
async def get_completed_batches():
    """
    Get all completed batch jobs

    Returns:
        List of completed batch jobs with their results
    """
    batches = batch_service.get_completed_batches()
    return {
        "completed_batches": len(batches),
        "batches": batches,
    }


# Health check endpoint
@router.get(
    "/render-batch/health",
    summary="Health check",
    description="Check batch rendering service health",
)
async def batch_health_check():
    """
    Health check for batch rendering service

    Returns:
        Service status and metrics
    """
    active = len(batch_service.active_jobs)
    completed = len(batch_service.completed_jobs)

    return {
        "status": "healthy",
        "active_batches": active,
        "completed_batches": completed,
        "max_concurrent": batch_service.max_concurrent_renders,
    }
