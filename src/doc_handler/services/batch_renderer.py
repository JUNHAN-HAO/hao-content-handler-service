"""
Batch Rendering Service

Provides functionality for rendering multiple documents concurrently with:
- Progress tracking and real-time updates
- Result aggregation and error handling
- Concurrent rendering with configurable worker count
- Detailed batch execution reports
"""

import asyncio
import logging
import uuid
from datetime import datetime
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, field, asdict
from enum import Enum
import json

logger = logging.getLogger(__name__)


class RenderStatus(str, Enum):
    """Status values for render operations"""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class BatchStatus(str, Enum):
    """Status values for batch operations"""
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    PARTIALLY_COMPLETED = "partially_completed"
    CANCELLED = "cancelled"


@dataclass
class RenderTask:
    """Individual render task within a batch"""
    task_id: str
    batch_id: str
    template_name: str
    template_data: Dict[str, Any]
    output_format: str = "pdf"
    status: RenderStatus = RenderStatus.PENDING
    result: Optional[bytes] = None
    error: Optional[str] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    duration_ms: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "task_id": self.task_id,
            "batch_id": self.batch_id,
            "template_name": self.template_name,
            "output_format": self.output_format,
            "status": self.status.value,
            "error": self.error,
            "duration_ms": self.duration_ms,
            "start_time": self.start_time.isoformat() if self.start_time else None,
            "end_time": self.end_time.isoformat() if self.end_time else None,
        }


@dataclass
class BatchRenderJob:
    """Batch render job containing multiple tasks"""
    batch_id: str
    status: BatchStatus = BatchStatus.QUEUED
    tasks: List[RenderTask] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.utcnow)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    total_tasks: int = 0
    completed_tasks: int = 0
    failed_tasks: int = 0
    cancelled_tasks: int = 0
    total_duration_ms: float = 0.0
    error_message: Optional[str] = None

    @property
    def progress_percentage(self) -> float:
        """Calculate progress percentage"""
        if self.total_tasks == 0:
            return 0.0
        return (self.completed_tasks / self.total_tasks) * 100

    @property
    def success_rate(self) -> float:
        """Calculate success rate"""
        if self.total_tasks == 0:
            return 0.0
        return ((self.total_tasks - self.failed_tasks) / self.total_tasks) * 100

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "batch_id": self.batch_id,
            "status": self.status.value,
            "created_at": self.created_at.isoformat(),
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "total_tasks": self.total_tasks,
            "completed_tasks": self.completed_tasks,
            "failed_tasks": self.failed_tasks,
            "cancelled_tasks": self.cancelled_tasks,
            "total_duration_ms": self.total_duration_ms,
            "progress_percentage": self.progress_percentage,
            "success_rate": self.success_rate,
            "error_message": self.error_message,
        }


class BatchRenderService:
    """Service for batch rendering operations"""

    def __init__(self, max_concurrent_renders: int = 5):
        """
        Initialize batch render service

        Args:
            max_concurrent_renders: Maximum number of concurrent rendering operations
        """
        self.max_concurrent_renders = max_concurrent_renders
        self.active_jobs: Dict[str, BatchRenderJob] = {}
        self.completed_jobs: Dict[str, BatchRenderJob] = {}
        self.logger = logging.getLogger(__name__)

    async def create_batch_job(
        self,
        tasks: List[Dict[str, Any]],
        render_callback: Callable,
        progress_callback: Optional[Callable] = None,
    ) -> BatchRenderJob:
        """
        Create and start a batch render job

        Args:
            tasks: List of render tasks with template_name, template_data, output_format
            render_callback: Async function to render a single task
            progress_callback: Optional callback for progress updates

        Returns:
            BatchRenderJob with status and progress tracking
        """
        batch_id = str(uuid.uuid4())
        job = BatchRenderJob(batch_id=batch_id, total_tasks=len(tasks))

        # Create render tasks
        for idx, task_data in enumerate(tasks):
            task = RenderTask(
                task_id=f"{batch_id}-{idx}",
                batch_id=batch_id,
                template_name=task_data.get("template_name", ""),
                template_data=task_data.get("template_data", {}),
                output_format=task_data.get("output_format", "pdf"),
            )
            job.tasks.append(task)

        self.active_jobs[batch_id] = job

        # Start rendering asynchronously
        asyncio.create_task(
            self._execute_batch(job, render_callback, progress_callback)
        )

        return job

    async def _execute_batch(
        self,
        job: BatchRenderJob,
        render_callback: Callable,
        progress_callback: Optional[Callable] = None,
    ) -> None:
        """Execute batch rendering with concurrency control"""
        try:
            job.status = BatchStatus.RUNNING
            job.started_at = datetime.utcnow()

            if progress_callback:
                await progress_callback(job)

            # Create semaphore for concurrency control
            semaphore = asyncio.Semaphore(self.max_concurrent_renders)

            async def render_with_semaphore(task: RenderTask) -> None:
                """Render task with semaphore control"""
                async with semaphore:
                    await self._render_task(
                        task, render_callback, job, progress_callback
                    )

            # Execute all tasks concurrently
            tasks = [render_with_semaphore(task) for task in job.tasks]
            await asyncio.gather(*tasks, return_exceptions=True)

            # Update final status
            job.completed_at = datetime.utcnow()
            if job.failed_tasks == 0:
                job.status = BatchStatus.COMPLETED
            elif job.failed_tasks < job.total_tasks:
                job.status = BatchStatus.PARTIALLY_COMPLETED
            else:
                job.status = BatchStatus.FAILED

            # Calculate total duration
            job.total_duration_ms = (
                job.completed_at - job.started_at
            ).total_seconds() * 1000

            # Move to completed jobs
            self.completed_jobs[job.batch_id] = job
            if job.batch_id in self.active_jobs:
                del self.active_jobs[job.batch_id]

            if progress_callback:
                await progress_callback(job)

            self.logger.info(
                f"Batch {job.batch_id} completed: "
                f"{job.completed_tasks}/{job.total_tasks} successful"
            )

        except Exception as e:
            job.status = BatchStatus.FAILED
            job.error_message = str(e)
            job.completed_at = datetime.utcnow()
            self.logger.error(f"Batch execution failed: {e}")

            if progress_callback:
                await progress_callback(job)

    async def _render_task(
        self,
        task: RenderTask,
        render_callback: Callable,
        job: BatchRenderJob,
        progress_callback: Optional[Callable] = None,
    ) -> None:
        """Render single task"""
        try:
            task.status = RenderStatus.IN_PROGRESS
            task.start_time = datetime.utcnow()

            # Call render callback
            result = await render_callback(
                template_name=task.template_name,
                template_data=task.template_data,
                output_format=task.output_format,
            )

            task.result = result
            task.status = RenderStatus.COMPLETED
            task.end_time = datetime.utcnow()
            task.duration_ms = (task.end_time - task.start_time).total_seconds() * 1000

            job.completed_tasks += 1

        except Exception as e:
            task.status = RenderStatus.FAILED
            task.error = str(e)
            task.end_time = datetime.utcnow()
            task.duration_ms = (task.end_time - task.start_time).total_seconds() * 1000

            job.failed_tasks += 1
            self.logger.error(
                f"Task {task.task_id} failed: {e}"
            )

        finally:
            if progress_callback:
                await progress_callback(job)

    async def get_batch_status(self, batch_id: str) -> Optional[BatchRenderJob]:
        """Get batch job status"""
        return self.active_jobs.get(batch_id) or self.completed_jobs.get(batch_id)

    async def get_batch_results(self, batch_id: str) -> Optional[Dict[str, Any]]:
        """Get completed batch results"""
        job = self.completed_jobs.get(batch_id)
        if not job:
            return None

        results = []
        for task in job.tasks:
            results.append({
                "task_id": task.task_id,
                "template_name": task.template_name,
                "status": task.status.value,
                "error": task.error,
                "duration_ms": task.duration_ms,
                "has_result": task.result is not None,
            })

        return {
            "batch_id": batch_id,
            "status": job.status.value,
            "progress_percentage": job.progress_percentage,
            "success_rate": job.success_rate,
            "total_tasks": job.total_tasks,
            "completed_tasks": job.completed_tasks,
            "failed_tasks": job.failed_tasks,
            "total_duration_ms": job.total_duration_ms,
            "tasks": results,
        }

    async def cancel_batch(self, batch_id: str) -> bool:
        """Cancel batch rendering"""
        job = self.active_jobs.get(batch_id)
        if not job:
            return False

        job.status = BatchStatus.CANCELLED
        for task in job.tasks:
            if task.status == RenderStatus.PENDING:
                task.status = RenderStatus.CANCELLED

        return True

    def get_active_batches(self) -> List[Dict[str, Any]]:
        """Get all active batch jobs"""
        return [job.to_dict() for job in self.active_jobs.values()]

    def get_completed_batches(self) -> List[Dict[str, Any]]:
        """Get all completed batch jobs"""
        return [job.to_dict() for job in self.completed_jobs.values()]


class BatchRenderReport:
    """Generate reports for batch rendering operations"""

    @staticmethod
    def generate_summary(job: BatchRenderJob) -> str:
        """Generate text summary of batch job"""
        summary = f"""
Batch Rendering Report
=====================

Batch ID: {job.batch_id}
Status: {job.status.value}
Progress: {job.progress_percentage:.1f}% ({job.completed_tasks}/{job.total_tasks})
Success Rate: {job.success_rate:.1f}%

Timing:
- Created: {job.created_at.isoformat()}
- Started: {job.started_at.isoformat() if job.started_at else 'N/A'}
- Completed: {job.completed_at.isoformat() if job.completed_at else 'N/A'}
- Duration: {job.total_duration_ms:.0f}ms

Results:
- Successful: {job.completed_tasks}
- Failed: {job.failed_tasks}
- Cancelled: {job.cancelled_tasks}

"""
        if job.error_message:
            summary += f"Error: {job.error_message}\n"

        return summary

    @staticmethod
    def generate_detailed_report(job: BatchRenderJob) -> Dict[str, Any]:
        """Generate detailed JSON report"""
        return {
            "batch": job.to_dict(),
            "tasks": [task.to_dict() for task in job.tasks],
            "summary": {
                "total_tasks": job.total_tasks,
                "completed_tasks": job.completed_tasks,
                "failed_tasks": job.failed_tasks,
                "cancelled_tasks": job.cancelled_tasks,
                "progress_percentage": job.progress_percentage,
                "success_rate": job.success_rate,
                "total_duration_ms": job.total_duration_ms,
            },
        }

    @staticmethod
    def generate_csv_report(job: BatchRenderJob) -> str:
        """Generate CSV report of tasks"""
        csv_lines = [
            "task_id,template_name,status,duration_ms,error"
        ]

        for task in job.tasks:
            csv_lines.append(
                f'"{task.task_id}","{task.template_name}",'
                f'"{task.status.value}","{task.duration_ms:.2f}",'
                f'"{task.error if task.error else ""}"'
            )

        return "\n".join(csv_lines)
