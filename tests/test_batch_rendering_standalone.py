"""
Standalone test suite for batch rendering functionality
Avoids conftest.py dependencies for clean testing
"""

import pytest
import asyncio
from datetime import datetime
from typing import Dict, Any
import json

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
    """Mock async render callback"""
    async def callback(template_name: str, template_data: Dict[str, Any], output_format: str) -> bytes:
        # Simulate rendering delay
        await asyncio.sleep(0.05)
        return f"rendered_{template_name}_{output_format}".encode()
    return callback


# ============================================================================
# Test Batch Render Service
# ============================================================================

class TestBatchRenderService:
    """Test BatchRenderService class"""

    def test_service_initialization(self, batch_service):
        """Test service initializes with correct concurrency"""
        assert batch_service is not None
        assert batch_service.max_concurrent_renders == 3

    def test_custom_concurrency(self):
        """Test service initializes with custom concurrency"""
        service = BatchRenderService(max_concurrent_renders=10)
        assert service.max_concurrent_renders == 10

    @pytest.mark.asyncio
    async def test_create_batch_job(self, batch_service, sample_tasks):
        """Test batch job creation"""
        async def dummy_callback(template_name, template_data, output_format):
            return b"dummy"
        
        job = await batch_service.create_batch_job(
            tasks=sample_tasks,
            render_callback=dummy_callback
        )
        
        assert job is not None
        assert job.batch_id is not None
        assert len(job.tasks) == 3
        assert job.status == BatchStatus.QUEUED

    @pytest.mark.asyncio
    async def test_batch_job_execution(self, batch_service, sample_tasks):
        """Test batch job execution and completion"""
        async def dummy_callback(template_name, template_data, output_format):
            await asyncio.sleep(0.01)
            return b"rendered_content"
        
        job = await batch_service.create_batch_job(
            tasks=sample_tasks,
            render_callback=dummy_callback
        )
        
        batch_id = job.batch_id
        
        # Wait for execution to complete
        await asyncio.sleep(0.2)
        
        final_job = await batch_service.get_batch_status(batch_id)
        assert final_job is not None
        assert final_job.status in [BatchStatus.COMPLETED, BatchStatus.RUNNING, BatchStatus.QUEUED]

    @pytest.mark.asyncio
    async def test_batch_progress_tracking(self, batch_service, sample_tasks):
        """Test batch progress tracking"""
        async def dummy_callback(template_name, template_data, output_format):
            await asyncio.sleep(0.01)
            return b"rendered"
        
        job = await batch_service.create_batch_job(
            tasks=sample_tasks,
            render_callback=dummy_callback
        )
        
        # Check job has progress tracking
        assert hasattr(job, 'progress_percentage')
        assert hasattr(job, 'success_rate')
        assert job.progress_percentage >= 0
        assert job.success_rate >= 0

    @pytest.mark.asyncio
    async def test_batch_results_aggregation(self, batch_service, sample_tasks):
        """Test batch results aggregation"""
        async def dummy_callback(template_name, template_data, output_format):
            await asyncio.sleep(0.01)
            return b"rendered"
        
        job = await batch_service.create_batch_job(
            tasks=sample_tasks,
            render_callback=dummy_callback
        )
        
        batch_id = job.batch_id
        
        # Wait for execution
        await asyncio.sleep(0.2)
        
        results = await batch_service.get_batch_results(batch_id)
        assert results is not None
        assert results.batch_id == batch_id

    @pytest.mark.asyncio
    async def test_batch_cancellation(self, batch_service, sample_tasks):
        """Test batch cancellation"""
        async def dummy_callback(template_name, template_data, output_format):
            await asyncio.sleep(0.1)
            return b"rendered"
        
        job = await batch_service.create_batch_job(
            tasks=sample_tasks,
            render_callback=dummy_callback
        )
        
        batch_id = job.batch_id
        
        # Cancel immediately
        cancelled_job = await batch_service.cancel_batch(batch_id)
        assert cancelled_job is not None
        assert cancelled_job.status == BatchStatus.CANCELLED


# ============================================================================
# Test Batch Render Job
# ============================================================================

class TestBatchRenderJob:
    """Test BatchRenderJob dataclass"""

    def test_job_initialization(self, sample_tasks):
        """Test job initializes correctly"""
        job = BatchRenderJob(
            batch_id="test-123",
            status=BatchStatus.QUEUED,
            tasks=[],
            created_at=datetime.now(),
        )
        
        assert job.batch_id == "test-123"
        assert job.status == BatchStatus.QUEUED
        assert job.created_at is not None

    def test_progress_calculation(self, sample_tasks):
        """Test progress percentage calculation"""
        now = datetime.now()
        job = BatchRenderJob(
            batch_id="batch-1",
            status=BatchStatus.RUNNING,
            tasks=[],
            created_at=now,
            total_tasks=2,
            completed_tasks=1,
            failed_tasks=0,
        )
        
        # 1 completed out of 2 = 50%
        assert job.progress_percentage == 50.0

    def test_success_rate_calculation(self):
        """Test success rate calculation"""
        now = datetime.now()
        job = BatchRenderJob(
            batch_id="batch-1",
            status=BatchStatus.PARTIALLY_COMPLETED,
            tasks=[],
            created_at=now,
            total_tasks=2,
            completed_tasks=1,
            failed_tasks=1,
        )
        
        # 1 success out of 2 = 50%
        assert job.success_rate == 50.0

    def test_job_to_dict(self):
        """Test job serialization to dict"""
        job = BatchRenderJob(
            batch_id="batch-1",
            status=BatchStatus.QUEUED,
            tasks=[],
            created_at=datetime.now(),
        )
        
        job_dict = job.to_dict()
        assert isinstance(job_dict, dict)
        assert job_dict["batch_id"] == "batch-1"
        assert job_dict["status"] == BatchStatus.QUEUED.value


# ============================================================================
# Test Render Task
# ============================================================================

class TestRenderTask:
    """Test RenderTask dataclass"""

    def test_task_initialization(self):
        """Test task initializes correctly"""
        now = datetime.now()
        task = RenderTask(
            task_id="task-1",
            batch_id="batch-1",
            template_name="invoice.html",
            template_data={"amount": 100},
            output_format="pdf",
            status=RenderStatus.PENDING,
            result=None,
            error=None,
        )
        
        assert task.task_id == "task-1"
        assert task.batch_id == "batch-1"
        assert task.template_name == "invoice.html"
        assert task.status == RenderStatus.PENDING

    def test_task_to_dict(self):
        """Test task serialization to dict"""
        now = datetime.now()
        task = RenderTask(
            task_id="task-1",
            batch_id="batch-1",
            template_name="invoice.html",
            template_data={"amount": 100},
            output_format="pdf",
            status=RenderStatus.COMPLETED,
            result=b"test",
            error=None,
            start_time=now,
            end_time=now,
        )
        
        task_dict = task.to_dict()
        assert isinstance(task_dict, dict)
        assert task_dict["task_id"] == "task-1"
        assert task_dict["status"] == RenderStatus.COMPLETED.value


# ============================================================================
# Test Batch Render Report
# ============================================================================

class TestBatchRenderReport:
    """Test BatchRenderReport class"""

    def test_generate_summary(self):
        """Test text summary generation"""
        now = datetime.now()
        job = BatchRenderJob(
            batch_id="batch-1",
            status=BatchStatus.COMPLETED,
            tasks=[],
            created_at=now,
            total_tasks=5,
            completed_tasks=5,
            failed_tasks=0,
        )
        
        summary = BatchRenderReport.generate_summary(job)
        assert isinstance(summary, str)
        assert "batch-1" in summary
        assert "COMPLETED" in summary or "completed" in summary

    def test_generate_detailed_report(self):
        """Test detailed JSON report generation"""
        now = datetime.now()
        job = BatchRenderJob(
            batch_id="batch-1",
            status=BatchStatus.COMPLETED,
            tasks=[],
            created_at=now,
            total_tasks=5,
            completed_tasks=5,
            failed_tasks=0,
        )
        
        report = BatchRenderReport.generate_detailed_report(job)
        assert isinstance(report, dict)
        assert "batch" in report
        assert "tasks" in report
        assert "summary" in report
        assert report["batch"]["batch_id"] == "batch-1"
        assert report["batch"]["status"] == BatchStatus.COMPLETED.value

    def test_generate_csv_report(self):
        """Test CSV report generation"""
        now = datetime.now()
        task = RenderTask(
            task_id="task-1",
            batch_id="batch-1",
            template_name="invoice.html",
            template_data={"amount": 100},
            output_format="pdf",
            status=RenderStatus.COMPLETED,
            result=b"test",
            error=None,
            start_time=now,
            end_time=now,
        )
        
        job = BatchRenderJob(
            batch_id="batch-1",
            status=BatchStatus.COMPLETED,
            tasks=[task],
            created_at=now,
            total_tasks=1,
            completed_tasks=1,
            failed_tasks=0,
        )
        
        csv_report = BatchRenderReport.generate_csv_report(job)
        assert isinstance(csv_report, str)
        assert "task_id" in csv_report
        assert "template_name" in csv_report
        assert "invoice.html" in csv_report


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
