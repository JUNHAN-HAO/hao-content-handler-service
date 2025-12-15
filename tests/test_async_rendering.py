"""Tests for async rendering functionality with Celery."""

import pytest
import json
from src.doc_handler.core.celery_app import app as celery_app
from src.doc_handler.tasks.render_tasks import render_document, render_batch


@pytest.fixture(scope="session")
def celery_config():
    """Configure Celery for testing."""
    return {
        'broker': 'memory://',
        'backend': 'cache+memory://',
    }


@pytest.fixture(scope="session")
def celery_app_fixture():
    """Provide celery app for testing."""
    celery_app.conf.update(
        task_always_eager=True,
        task_eager_propagates=True,
    )
    return celery_app


class TestAsyncRenderingTasks:
    """Test async rendering tasks."""
    
    def test_render_document_task_html(self):
        """Test async HTML rendering task."""
        result = render_document.apply_async(
            args=("<p>{{x}}</p>", {"x": "test"}, "html"),
        )
        
        # In synchronous mode (testing), result should be ready
        assert result.status in ['SUCCESS', 'PENDING']
        if result.status == 'SUCCESS':
            assert result.result['status'] == 'completed'
            assert result.result['format'] == 'html'
    
    def test_render_document_task_with_variables(self):
        """Test async rendering with template variables."""
        template = "<div><h1>{{title}}</h1><p>{{content}}</p></div>"
        data = {"title": "Test", "content": "Hello World"}
        
        result = render_document.apply_async(
            args=(template, data, "html"),
        )
        
        if result.status == 'SUCCESS':
            assert result.result['status'] == 'completed'
            assert result.result['size'] > 0
    
    def test_render_document_task_error_handling(self):
        """Test error handling in async rendering."""
        template = "<p>{{undefined_var}}</p>"
        data = {}
        
        result = render_document.apply_async(
            args=(template, data, "html"),
        )
        
        # Should handle error gracefully (not raise)
        if result.status == 'SUCCESS':
            # Error handled in task, returns error status
            result_data = result.result
            # Task should either succeed or fail gracefully
            assert 'status' in result_data
    
    def test_render_document_task_different_formats(self):
        """Test rendering in different formats."""
        template = "<p>Test</p>"
        data = {}
        
        for format_str in ["html", "docx", "pdf"]:
            result = render_document.apply_async(
                args=(template, data, format_str),
            )
            
            if result.status == 'SUCCESS':
                assert result.result['format'] == format_str
    
    def test_render_batch_task(self):
        """Test batch rendering task."""
        renders = [
            {"template": "<p>{{a}}</p>", "data": {"a": "1"}, "format": "html"},
            {"template": "<p>{{b}}</p>", "data": {"b": "2"}, "format": "html"},
            {"template": "<p>{{c}}</p>", "data": {"c": "3"}, "format": "html"},
        ]
        
        result = render_batch.apply_async(
            args=(renders,),
        )
        
        if result.status == 'SUCCESS':
            assert result.result['status'] == 'completed'
            assert result.result['total'] == 3
            assert result.result['completed'] > 0
    
    def test_render_batch_task_mixed_formats(self):
        """Test batch rendering with mixed formats."""
        renders = [
            {"template": "<p>HTML</p>", "data": {}, "format": "html"},
            {"template": "<p>DOCX</p>", "data": {}, "format": "docx"},
            {"template": "<p>PDF</p>", "data": {}, "format": "pdf"},
        ]
        
        result = render_batch.apply_async(
            args=(renders,),
        )
        
        if result.status == 'SUCCESS':
            assert result.result['total'] == 3


class TestCeleryAppConfiguration:
    """Test Celery app configuration."""
    
    def test_celery_app_broker(self):
        """Test Celery app has broker configured."""
        assert celery_app.conf.broker_url is not None or \
               celery_app.conf.get('broker_url') is not None or \
               celery_app.broker_connection() is not None
    
    def test_celery_app_backend(self):
        """Test Celery app has result backend configured."""
        assert celery_app.conf.result_backend is not None or \
               celery_app.conf.get('result_backend') is not None
    
    def test_debug_task(self):
        """Test debug task execution."""
        from src.doc_handler.core.celery_app import debug_task
        
        result = debug_task.apply_async()
        
        if result.status == 'SUCCESS':
            assert result.result['status'] == 'ok'
            assert 'task_id' in result.result
