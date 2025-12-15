"""Async rendering tasks."""

from celery import current_task
from src.doc_handler.core.celery_app import app
from src.doc_handler.renderers.factory import RendererFactory
import json
import logging

logger = logging.getLogger(__name__)


@app.task(bind=True, name='render_document')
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
        logger.info(f"Starting render task {self.request.id} for format {format}")
        
        # Update task state to show progress
        current_task.update_state(
            state='PROGRESS',
            meta={
                'current': 0,
                'total': 3,
                'status': 'Starting render...',
                'task_id': self.request.id,
            }
        )
        
        # Get renderer
        logger.debug(f"Getting renderer for format: {format}")
        renderer = RendererFactory.get_renderer(format)
        
        # Update progress
        current_task.update_state(
            state='PROGRESS',
            meta={
                'current': 1,
                'total': 3,
                'status': 'Rendering template...',
                'task_id': self.request.id,
            }
        )
        
        # Render document
        logger.debug(f"Rendering template (length: {len(template)} chars)")
        rendered_bytes = renderer.render(template, data)
        
        # Update progress
        current_task.update_state(
            state='PROGRESS',
            meta={
                'current': 2,
                'total': 3,
                'status': 'Encoding result...',
                'task_id': self.request.id,
            }
        )
        
        logger.info(f"Render task {self.request.id} completed successfully ({len(rendered_bytes)} bytes)")
        
        # Return result
        return {
            'status': 'completed',
            'format': format,
            'size': len(rendered_bytes),
            'error': None,
        }
    
    except Exception as e:
        logger.error(f"Render task {self.request.id} failed: {str(e)}", exc_info=True)
        return {
            'status': 'failed',
            'format': format,
            'size': 0,
            'error': str(e),
        }


@app.task(bind=True, name='render_batch')
def render_batch(self, renders: list):
    """
    Async task to render multiple documents.
    
    Args:
        renders: List of {'template': str, 'data': dict, 'format': str}
    
    Returns:
        Dictionary with batch results
    """
    logger.info(f"Starting batch render task {self.request.id} for {len(renders)} items")
    
    results = []
    
    for i, render_request in enumerate(renders):
        try:
            # Update progress
            progress = {
                'current': i,
                'total': len(renders),
                'status': f'Rendering {i+1}/{len(renders)}...',
                'task_id': self.request.id,
            }
            current_task.update_state(state='PROGRESS', meta=progress)
            
            # Extract parameters
            template = render_request['template']
            data = render_request['data']
            format_str = render_request.get('format', 'html')
            
            logger.debug(f"Batch item {i}: rendering as {format_str}")
            
            # Render each document
            renderer = RendererFactory.get_renderer(format_str)
            rendered_bytes = renderer.render(template, data)
            
            results.append({
                'status': 'completed',
                'format': format_str,
                'size': len(rendered_bytes),
                'index': i,
            })
        
        except Exception as e:
            logger.error(f"Batch item {i} failed: {str(e)}", exc_info=True)
            results.append({
                'status': 'failed',
                'format': render_request.get('format', 'html'),
                'size': 0,
                'error': str(e),
                'index': i,
            })
    
    logger.info(f"Batch render task {self.request.id} completed")
    
    return {
        'status': 'completed',
        'total': len(renders),
        'completed': sum(1 for r in results if r['status'] == 'completed'),
        'failed': sum(1 for r in results if r['status'] == 'failed'),
        'results': results,
    }
