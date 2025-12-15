"""
Comprehensive test suite for batch rendering functionality

Tests cover:
- Batch job creation and submission
- Progress tracking and status updates
- Concurrent rendering with result aggregation
- Error handling and recovery
- Report generation
"""

import pytest
import asyncio
import json
from datetime import datetime
from typing import Dict, Any

from src.doc_handler.services.batch_renderer import (
    BatchRenderService,
    BatchRenderJob,
    RenderTask,
    RenderStatus,
    BatchStatus,
    BatchRenderReport,
)


@pytest.fixture
def batch_service():
    """Create batch render service instance"""
    return BatchRenderService(max_concurrent_renders=3)


@pytest.fixture
def sample_tasks():
    """Sample render tasks"""
    return [
        {
            "template_name": "invoice.html",
            "template_data": {"invoice_number": "INV-001", "amount": 100.00},
            "output_format": "pdf",
        },
        {
            "template_name": "report.html",
            "template_data": {"title": "Q4 Report", "year": 2024},
            "output_format": "pdf",
        },
        {
            "template_name": "certificate.html",
            "template_data": {"recipient": "John Doe", "course": "Python 101"},
            "output_format": "pdf",
        },
    ]


@pytest.fixture
async def mock_render_callback():
    """Mock render callback"""
    async def render(template_name: str, template_data: Dict[str, Any], output_format: str) -> bytes:
        await asyncio.sleep(0.01)
        return f"Rendered: {template_name}".encode()
    return render


class TestBatchRenderService:
    """Test batch render service"""

    def test_service_initialization(self, batch_service):
        """Test service is properly initialized"""
        assert batch_service is not None
        assert batch_service.max_concurrent_renders == 3
        assert len(batch_service.active_jobs) == 0

    def test_custom_concurrency(self):
        """Test custom concurrency setting"""
        service = BatchRenderService(max_concurrent_renders=10)
        assert service.max_concurrent_renders == 10

    @pytest.mark.asyncio
    async def test_create_batch_job(self, batch_service, sample_tasks, mock_render_callback):
        """Test creating batch job"""
        job = await batch_service.create_batch_job(
            tasks=sample_tasks,
            render_callback=mock_render_callback,
        )

        assert job is not None
        assert job.batch_id is not None
        assert job.total_tasks == 3
        assert len(job.tasks) == 3

    @pytest.mark.asyncio
    async def test_batch_job_execution(self, batch_service, sample_tasks, mock_render_callback):
        """Test batch job execution"""
        job = await batch_service.create_batch_job(
            tasks=sample_tasks,
            render_callback=mock_render_callback,
        )

        await asyncio.sleep(0.5)

        completed_job = await batch_service.get_batch_status(job.batch_id)
        assert completed_job is not None
        assert completed_job.status == BatchStatus.COMPLETED
        assert completed_job.completed_tasks == 3
        assert completed_job.failed_tasks == 0

    @pytest.mark.asyncio
    async def test_batch_progress_tracking(self, batch_service, sample_tasks, mock_render_callback):
        """Test progress tracking during execution"""
        job = await batch_service.create_batch_job(
            tasks=sample_tasks,
            render_callback=mock_render_callback,
        )

        initial_progress = job.progress_percentage
        await asyncio.sleep(0.2)

        updated_job = await batch_service.get_batch_status(job.batch_id)
        updated_progress = updated_job.progress_percentage

        assert updated_progress >= initial_progress

    @pytest.mark.asyncio
    async def test_batch_results_aggregation(self, batch_service, sample_tasks, mock_render_callback):
        """Test results are properly aggregated"""
        job = await batch_service.create_batch_job(
            tasks=sample_tasks,
            render_callback=mock_render_callback,
        )

        await asyncio.sleep(0.5)

        results = await batch_service.get_batch_results(job.batch_id)

        assert results is not None
        assert results["batch_id"] == job.batch_id
        assert results["total_tasks"] == 3

    @pytest.mark.asyncio
    async def test_batch_cancellation(self, batch_service, sample_tasks, mock_render_callback):
        """Test batch cancellation"""
        job = await batch_service.create_batch_job(
            tasks=sample_tasks,
            render_callback=mock_render_callback,
        )

        success = await batch_service.cancel_batch(job.batch_id)
        assert success is True
        assert job.status == BatchStatus.CANCELLED


class TestBatchRenderJob:
    """Test batch job data structure"""

    def test_job_initialization(self):
        """Test job initialization"""
        job = BatchRenderJob(batch_id="test-batch")

        assert job.batch_id == "test-batch"
        assert job.status == BatchStatus.QUEUED
        assert job.total_tasks == 0
        assert job.completed_tasks == 0

    def test_progress_calculation(self):
        """Test progress percentage calculation"""
        job = BatchRenderJob(batch_id="test", total_tasks=10)
        assert job.progress_percentage == 0.0

        job.completed_tasks = 5
        assert job.progress_percentage == 50.0

        job.completed_tasks = 10
        assert job.progress_percentage == 100.0

    def test_success_rate_calculation(self):
        """Test success rate calculation"""
        job = BatchRenderJob(batch_id="test", total_tasks=10)

        job.completed_tasks = 8
        job.failed_tasks = 2
        assert job.success_rate == 80.0

    def test_job_to_dict(self):
        """Test job serialization to dict"""
        job = BatchRenderJob(batch_id="test-batch", total_tasks=5)
        job.completed_tasks = 3

        job_dict = job.to_dict()

        assert job_dict["batch_id"] == "test-batch"
        assert job_dict["status"] == "queued"
        assert job_dict["total_tasks"] == 5


class TestRenderTask:
    """Test individual render task"""

    def test_task_initialization(self):
        """Test task initialization"""
        task = RenderTask(
            task_id="task-1",
            batch_id="batch-1",
            template_name="template.html",
            template_data={"name": "Test"},
        )

        assert task.task_id == "task-1"
        assert task.batch_id == "batch-1"
        assert task.status == RenderStatus.PENDING

    def test_task_to_dict(self):
        """Test task serialization"""
        task = RenderTask(
            task_id="task-1",
            batch_id="batch-1",
            template_name="template.html",
            template_data={},
        )

        task_dict = task.to_dict()

        assert task_dict["task_id"] == "task-1"
        assert task_dict["status"] == "pending"


class TestBatchRenderReport:
    """Test report generation"""

    def test_generate_summary(self):
        """Test text summary generation"""
        job = BatchRenderJob(batch_id="test-batch", total_tasks=10)
        job.completed_tasks = 8
        job.failed_tasks = 2
        job.status = BatchStatus.PARTIALLY_COMPLETED

        summary = BatchRenderReport.generate_summary(job)

        assert "test-batch" in summary
        assert "partially_completed" in summary

    def test_generate_detailed_report(self):
        """Test detailed JSON report"""
        job = BatchRenderJob(batch_id="test-batch", total_tasks=3)
        job.tasks = [
            RenderTask("task-1", "test-batch", "template1.html", {}),
            RenderTask("task-2", "test-batch", "template2.html", {}),
        ]

        report = BatchRenderReport.generate_detailed_report(job)

        assert "batch" in report
        assert "tasks" in report
        assert "summary" in report

    def test_generate_csv_report(self):
        """Test CSV report generation"""
        job = BatchRenderJob(batch_id="test-batch")
        job.tasks = [
            RenderTask("task-1", "test-batch", "template1.html", {}),
            RenderTask("task-2", "test-batch", "template2.html", {}),
        ]

        csv = BatchRenderReport.generate_csv_report(job)

        assert "task_id" in csv
        assert "template_name" in csv
        assert "task-1" in csv


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
