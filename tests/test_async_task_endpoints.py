"""Tests for async task endpoints."""

import pytest
import time
from httpx import Client


class TestTaskEndpoints:
    """Test async task management endpoints."""
    
    def test_render_async_endpoint_success(self, client: Client):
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
        assert data["task_id"] is not None
        assert "status" in data
    
    def test_render_async_endpoint_docx(self, client: Client):
        """Test async rendering for DOCX format."""
        response = client.post(
            "/v1/tasks/render-async",
            json={
                "template": "<p>Document</p>",
                "data": {},
                "format": "docx"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        # Task response should have task_id and status
        assert "task_id" in data
        assert data["status"] is not None
    
    def test_render_async_endpoint_pdf(self, client: Client):
        """Test async rendering for PDF format."""
        response = client.post(
            "/v1/tasks/render-async",
            json={
                "template": "<p>Document</p>",
                "data": {},
                "format": "pdf"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "task_id" in data
    
    def test_get_task_status_endpoint(self, client: Client):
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
        
        assert submit_response.status_code == 200
        task_id = submit_response.json()["task_id"]
        
        # Check status
        status_response = client.get(f"/v1/tasks/{task_id}")
        assert status_response.status_code == 200
        
        data = status_response.json()
        assert data["task_id"] == task_id
        assert "status" in data
    
    def test_get_task_status_with_progress(self, client: Client):
        """Test that task status includes progress info."""
        # Submit task
        submit_response = client.post(
            "/v1/tasks/render-async",
            json={
                "template": "<p>{{x}}</p>",
                "data": {"x": "value"},
                "format": "html"
            }
        )
        
        task_id = submit_response.json()["task_id"]
        
        # Poll for status (might be in progress or completed)
        status_response = client.get(f"/v1/tasks/{task_id}")
        
        assert status_response.status_code == 200
        data = status_response.json()
        
        # Should have one of these statuses
        assert data["status"] in ["PENDING", "PROGRESS", "SUCCESS", "FAILURE"]
    
    def test_render_batch_async_endpoint(self, client: Client):
        """Test POST /v1/tasks/render-batch-async endpoint."""
        response = client.post(
            "/v1/tasks/render-batch-async",
            json={
                "renders": [
                    {"template": "<p>1</p>", "data": {}, "format": "html"},
                    {"template": "<p>2</p>", "data": {}, "format": "html"},
                    {"template": "<p>3</p>", "data": {}, "format": "html"},
                ]
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "task_id" in data
    
    def test_get_batch_task_status(self, client: Client):
        """Test getting status of batch task."""
        # Submit batch
        submit_response = client.post(
            "/v1/tasks/render-batch-async",
            json={
                "renders": [
                    {"template": "<p>A</p>", "data": {}, "format": "html"},
                    {"template": "<p>B</p>", "data": {}, "format": "html"},
                ]
            }
        )
        
        task_id = submit_response.json()["task_id"]
        
        # Get status
        status_response = client.get(f"/v1/tasks/{task_id}")
        assert status_response.status_code == 200
        data = status_response.json()
        assert "status" in data
    
    def test_cancel_task_endpoint(self, client: Client):
        """Test DELETE /v1/tasks/{task_id} cancellation."""
        # Submit task
        submit_response = client.post(
            "/v1/tasks/render-async",
            json={
                "template": "<p>test</p>",
                "data": {},
                "format": "html"
            }
        )
        
        task_id = submit_response.json()["task_id"]
        
        # Cancel task
        cancel_response = client.delete(f"/v1/tasks/{task_id}")
        assert cancel_response.status_code == 200
        
        data = cancel_response.json()
        assert data["status"] == "cancelled"
        assert data["task_id"] == task_id
    
    def test_render_async_endpoint_invalid_format(self, client: Client):
        """Test async rendering with invalid format."""
        response = client.post(
            "/v1/tasks/render-async",
            json={
                "template": "<p>test</p>",
                "data": {},
                "format": "invalid_format"
            }
        )
        
        # Should either fail immediately or accept (then fail in task)
        # For now, we allow it to be queued
        if response.status_code == 200:
            task_id = response.json()["task_id"]
            # Task might fail, which is ok
        else:
            assert response.status_code in [400, 422]  # Validation error
    
    def test_render_async_with_large_template(self, client: Client):
        """Test async rendering with large template."""
        # Create large template
        large_template = "<div>" + "<p>{{item}}</p>" * 1000 + "</div>"
        data = {"item": "test"}
        
        response = client.post(
            "/v1/tasks/render-async",
            json={
                "template": large_template,
                "data": data,
                "format": "html"
            }
        )
        
        assert response.status_code == 200
        task_id = response.json()["task_id"]
        assert task_id is not None
    
    def test_get_nonexistent_task(self, client: Client):
        """Test getting status of nonexistent task."""
        response = client.get("/v1/tasks/nonexistent_task_id_12345")
        
        # Should return 200 with PENDING/UNKNOWN status
        assert response.status_code == 200
        data = response.json()
        assert "status" in data


class TestTaskWorkflow:
    """Test complete async task workflows."""
    
    def test_submit_check_status_workflow(self, client: Client):
        """Test complete workflow: submit → check status."""
        # Submit
        submit_resp = client.post(
            "/v1/tasks/render-async",
            json={
                "template": "<p>Workflow Test</p>",
                "data": {},
                "format": "html"
            }
        )
        assert submit_resp.status_code == 200
        task_id = submit_resp.json()["task_id"]
        
        # Check multiple times (polling)
        for _ in range(3):
            status_resp = client.get(f"/v1/tasks/{task_id}")
            assert status_resp.status_code == 200
            
            status_data = status_resp.json()
            assert "status" in status_data
            
            # If completed, should have result
            if status_data["status"] == "SUCCESS":
                assert "result" in status_data
                break
            
            time.sleep(0.1)
    
    def test_batch_workflow(self, client: Client):
        """Test batch rendering workflow."""
        # Submit batch
        submit_resp = client.post(
            "/v1/tasks/render-batch-async",
            json={
                "renders": [
                    {"template": "<p>{{x}}</p>", "data": {"x": "1"}, "format": "html"},
                    {"template": "<p>{{x}}</p>", "data": {"x": "2"}, "format": "html"},
                ]
            }
        )
        assert submit_resp.status_code == 200
        task_id = submit_resp.json()["task_id"]
        
        # Check status
        status_resp = client.get(f"/v1/tasks/{task_id}")
        assert status_resp.status_code == 200
        data = status_resp.json()
        assert "status" in data
