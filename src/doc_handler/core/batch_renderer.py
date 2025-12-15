"""
Batch Document Rendering System

Supports:
- Multiple document rendering in parallel
- Progress tracking and real-time updates
- Concurrent rendering with result aggregation
- Error handling and recovery
- Batch status monitoring
"""

import logging
import uuid
import asyncio
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field, asdict
from enum import Enum
from pathlib import Path

logger = logging.getLogger(__name__)


class BatchStatus(str, Enum):
    """Batch rendering status states"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class DocumentStatus(str, Enum):
    """Individual document status states"""
    PENDING = "pending"
    RENDERING = "rendering"
    SUCCESS = "success"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class DocumentRenderJob:
    """Represents a single document to render"""
    doc_id: str
    template_name: str
    template_data: Dict[str, Any]
    format_type: str = "html"  # html, pdf, docx
    output_path: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return asdict(self)


@dataclass
class DocumentResult:
    """Result of rendering a single document"""
    doc_id: str
    status: DocumentStatus
    output_path: Optional[str] = None
    file_size: Optional[int] = None
    render_time: float = 0.0
    error_message: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        data = asdict(self)
        data['status'] = self.status.value
        return data


@dataclass
class BatchRenderResult:
    """Result of batch rendering operation"""
    batch_id: str
    status: BatchStatus
    created_at: str
    completed_at: Optional[str] = None
    total_documents: int = 0
    successful: int = 0
    failed: int = 0
    skipped: int = 0
    total_render_time: float = 0.0
    average_render_time: float = 0.0
    documents: List[DocumentResult] = field(default_factory=list)
    error_summary: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        data = asdict(self)
        data['status'] = self.status.value
        data['documents'] = [doc.to_dict() for doc in self.documents]
        return data


class BatchRenderProgress:
    """Tracks progress of batch rendering"""
    
    def __init__(self, batch_id: str, total_documents: int):
        """Initialize progress tracker"""
        self.batch_id = batch_id
        self.total_documents = total_documents
        self.completed = 0
        self.failed = 0
        self.start_time = datetime.utcnow()
        self._lock = asyncio.Lock()
        self.results: Dict[str, DocumentResult] = {}
    
    async def update(self, doc_id: str, status: DocumentStatus, 
                    **kwargs) -> None:
        """Update progress for a document"""
        async with self._lock:
            self.completed += 1
            if status == DocumentStatus.FAILED:
                self.failed += 1
            
            result = DocumentResult(
                doc_id=doc_id,
                status=status,
                **kwargs
            )
            self.results[doc_id] = result
            
            logger.info(
                f"Batch {self.batch_id}: Document {doc_id} "
                f"- Status: {status.value}, Progress: "
                f"{self.completed}/{self.total_documents}"
            )
    
    def get_progress(self) -> Dict[str, Any]:
        """Get current progress"""
        elapsed = (datetime.utcnow() - self.start_time).total_seconds()
        percentage = int((self.completed / self.total_documents) * 100)
        
        return {
            "batch_id": self.batch_id,
            "completed": self.completed,
            "total": self.total_documents,
            "percentage": percentage,
            "failed": self.failed,
            "elapsed_seconds": elapsed,
            "estimated_remaining": self._estimate_remaining(elapsed) if self.completed > 0 else None
        }
    
    def _estimate_remaining(self, elapsed: float) -> float:
        """Estimate remaining time"""
        if self.completed == 0:
            return 0
        avg_per_doc = elapsed / self.completed
        remaining = self.total_documents - self.completed
        return avg_per_doc * remaining
    
    def get_results(self) -> List[DocumentResult]:
        """Get all results"""
        return list(self.results.values())


class BatchRenderer:
    """Manages batch document rendering operations"""
    
    def __init__(self, max_concurrent: int = 5):
        """
        Initialize batch renderer
        
        Args:
            max_concurrent: Maximum concurrent rendering operations
        """
        self.max_concurrent = max_concurrent
        self.batches: Dict[str, BatchRenderProgress] = {}
        self.results: Dict[str, BatchRenderResult] = {}
        self._lock = asyncio.Lock()
        self.logger = logging.getLogger(__name__)
    
    async def render_batch(self, documents: List[DocumentRenderJob],
                          render_func) -> str:
        """
        Render multiple documents concurrently
        
        Args:
            documents: List of documents to render
            render_func: Async function to render individual document
            
        Returns:
            Batch ID for tracking progress
        """
        batch_id = str(uuid.uuid4())
        
        # Initialize progress tracker
        progress = BatchRenderProgress(batch_id, len(documents))
        
        async with self._lock:
            self.batches[batch_id] = progress
        
        # Start rendering
        asyncio.create_task(
            self._process_batch(batch_id, documents, render_func, progress)
        )
        
        return batch_id
    
    async def _process_batch(self, batch_id: str, 
                           documents: List[DocumentRenderJob],
                           render_func, progress: BatchRenderProgress) -> None:
        """Process batch rendering"""
        start_time = datetime.utcnow()
        
        # Create semaphore for concurrency control
        semaphore = asyncio.Semaphore(self.max_concurrent)
        
        # Create rendering tasks
        tasks = [
            self._render_document(doc, render_func, semaphore, progress)
            for doc in documents
        ]
        
        # Execute all tasks
        await asyncio.gather(*tasks, return_exceptions=True)
        
        # Compile final result
        end_time = datetime.utcnow()
        total_time = (end_time - start_time).total_seconds()
        
        results = progress.get_results()
        successful = sum(1 for r in results if r.status == DocumentStatus.SUCCESS)
        failed = sum(1 for r in results if r.status == DocumentStatus.FAILED)
        skipped = sum(1 for r in results if r.status == DocumentStatus.SKIPPED)
        
        avg_time = total_time / len(documents) if documents else 0
        
        batch_result = BatchRenderResult(
            batch_id=batch_id,
            status=BatchStatus.COMPLETED if failed == 0 else BatchStatus.FAILED,
            created_at=progress.start_time.isoformat(),
            completed_at=end_time.isoformat(),
            total_documents=len(documents),
            successful=successful,
            failed=failed,
            skipped=skipped,
            total_render_time=total_time,
            average_render_time=avg_time,
            documents=results,
            error_summary=self._generate_error_summary(results) if failed > 0 else None
        )
        
        async with self._lock:
            self.results[batch_id] = batch_result
        
        self.logger.info(
            f"Batch {batch_id} completed: "
            f"{successful} successful, {failed} failed, {skipped} skipped. "
            f"Total time: {total_time:.2f}s"
        )
    
    async def _render_document(self, document: DocumentRenderJob, 
                              render_func, semaphore: asyncio.Semaphore,
                              progress: BatchRenderProgress) -> None:
        """Render a single document"""
        async with semaphore:
            try:
                render_start = datetime.utcnow()
                
                # Call rendering function
                output_path, file_size = await render_func(document)
                
                render_time = (datetime.utcnow() - render_start).total_seconds()
                
                await progress.update(
                    document.doc_id,
                    DocumentStatus.SUCCESS,
                    output_path=output_path,
                    file_size=file_size,
                    render_time=render_time
                )
                
            except Exception as e:
                render_time = (datetime.utcnow() - render_start).total_seconds()
                
                self.logger.error(
                    f"Error rendering document {document.doc_id}: {str(e)}"
                )
                
                await progress.update(
                    document.doc_id,
                    DocumentStatus.FAILED,
                    error_message=str(e),
                    render_time=render_time
                )
    
    def get_batch_progress(self, batch_id: str) -> Optional[Dict[str, Any]]:
        """Get progress for a batch"""
        if batch_id not in self.batches:
            return None
        
        progress = self.batches[batch_id]
        return progress.get_progress()
    
    def get_batch_result(self, batch_id: str) -> Optional[BatchRenderResult]:
        """Get final result for a batch"""
        return self.results.get(batch_id)
    
    def get_batch_status(self, batch_id: str) -> Optional[str]:
        """Get status of a batch"""
        # Check if batch is still processing
        if batch_id in self.batches and batch_id not in self.results:
            return BatchStatus.PROCESSING.value
        
        # Check if completed
        if batch_id in self.results:
            return self.results[batch_id].status.value
        
        return None
    
    def cancel_batch(self, batch_id: str) -> bool:
        """Cancel a batch (future implementation)"""
        if batch_id in self.results:
            result = self.results[batch_id]
            if result.status == BatchStatus.PROCESSING:
                result.status = BatchStatus.CANCELLED
                return True
        return False
    
    def cleanup_batch(self, batch_id: str) -> bool:
        """Clean up batch data"""
        if batch_id in self.batches:
            del self.batches[batch_id]
        if batch_id in self.results:
            del self.results[batch_id]
        return True
    
    def _generate_error_summary(self, results: List[DocumentResult]) -> str:
        """Generate summary of errors"""
        failed = [r for r in results if r.status == DocumentStatus.FAILED]
        
        summary_lines = [f"Failed {len(failed)} documents:"]
        for result in failed[:5]:  # Show first 5 errors
            summary_lines.append(f"  • {result.doc_id}: {result.error_message}")
        
        if len(failed) > 5:
            summary_lines.append(f"  ... and {len(failed) - 5} more")
        
        return "\n".join(summary_lines)
    
    def get_stats(self) -> Dict[str, Any]:
        """Get overall statistics"""
        total_batches = len(self.batches) + len(self.results)
        completed_batches = len(self.results)
        processing_batches = len(self.batches)
        
        total_docs = sum(
            len(r.documents) for r in self.results.values()
        )
        successful_docs = sum(
            r.successful for r in self.results.values()
        )
        failed_docs = sum(
            r.failed for r in self.results.values()
        )
        
        return {
            "total_batches": total_batches,
            "completed_batches": completed_batches,
            "processing_batches": processing_batches,
            "total_documents": total_docs,
            "successful_documents": successful_docs,
            "failed_documents": failed_docs,
            "success_rate": (successful_docs / total_docs * 100) if total_docs > 0 else 0
        }


def create_batch_renderer(max_concurrent: int = 5) -> BatchRenderer:
    """Factory function to create batch renderer"""
    return BatchRenderer(max_concurrent=max_concurrent)
