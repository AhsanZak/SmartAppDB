"""
Batch Document Processing
For bulk upload and processing
"""
from typing import List, Dict, Any
import asyncio
from concurrent.futures import ThreadPoolExecutor
from app.modules.knowledge_bases.rag_service import rag_service
from app.core.logger import logger


class BatchProcessor:
    """
    Batch processing for multiple documents.
    Optimized for speed with parallel processing.
    """
    
    def __init__(self, max_workers: int = 4):
        """
        Initialize batch processor.
        
        Args:
            max_workers: Maximum parallel workers
        """
        self.max_workers = max_workers
        self.executor = ThreadPoolExecutor(max_workers=max_workers)
    
    async def process_multiple_documents(
        self,
        kb_id: str,
        documents: List[Dict[str, Any]],
        progress_callback: Any = None,
    ) -> List[Dict[str, Any]]:
        """
        Process multiple documents in parallel.
        
        Args:
            kb_id: Knowledge base ID
            documents: List of document info dicts
            progress_callback: Optional callback for progress updates
            
        Returns:
            List of processing results
        """
        results = []
        total = len(documents)
        
        logger.info(f"Starting batch processing of {total} documents")
        
        for i, doc_info in enumerate(documents, 1):
            try:
                logger.info(f"Processing document {i}/{total}: {doc_info['original_name']}")
                
                chunk_count, vector_ids = await rag_service.process_document(
                    kb_id=kb_id,
                    document_id=doc_info['document_id'],
                    file_path=doc_info['file_path'],
                    file_type=doc_info['file_type'],
                    metadata=doc_info.get('metadata'),
                )
                
                results.append({
                    "document_id": doc_info['document_id'],
                    "status": "success",
                    "chunks": chunk_count,
                    "vectors": len(vector_ids),
                })
                
                # Call progress callback if provided
                if progress_callback:
                    await progress_callback(i, total, doc_info['document_id'])
                
            except Exception as e:
                logger.error(f"Failed to process document {doc_info['original_name']}: {e}")
                results.append({
                    "document_id": doc_info['document_id'],
                    "status": "failed",
                    "error": str(e),
                })
        
        logger.info(f"Batch processing completed: {len([r for r in results if r['status'] == 'success'])}/{total} successful")
        return results
    
    async def reprocess_knowledge_base(
        self,
        kb_id: str,
        documents: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """
        Reprocess all documents in a knowledge base.
        Useful for updating embeddings or changing chunking strategy.
        
        Args:
            kb_id: Knowledge base ID
            documents: List of documents to reprocess
            
        Returns:
            Processing summary
        """
        logger.info(f"Starting knowledge base reprocessing: {kb_id}")
        
        # Delete existing vectors
        # (Will be implemented when needed)
        
        # Process all documents
        results = await self.process_multiple_documents(kb_id, documents)
        
        success_count = sum(1 for r in results if r['status'] == 'success')
        fail_count = sum(1 for r in results if r['status'] == 'failed')
        
        return {
            "total_documents": len(documents),
            "successful": success_count,
            "failed": fail_count,
            "results": results,
        }


# Global instance
batch_processor = BatchProcessor(max_workers=4)

