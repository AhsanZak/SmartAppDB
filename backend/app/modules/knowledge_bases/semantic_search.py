"""
Advanced Semantic Search Engine
Multi-modal search with filters and facets
"""
from typing import List, Dict, Any, Optional
from datetime import datetime
from app.shared.qdrant_client import qdrant_service
from app.modules.knowledge_bases.rag_service import rag_service
from app.core.logger import logger


class SemanticSearchEngine:
    """
    Advanced semantic search engine with multiple strategies.
    Superior to simple vector search.
    """
    
    @staticmethod
    async def hybrid_search(
        kb_id: str,
        query: str,
        filters: Optional[Dict[str, Any]] = None,
        top_k: int = 10,
        alpha: float = 0.5,  # Balance between semantic and keyword
    ) -> List[Dict[str, Any]]:
        """
        Hybrid search combining semantic + keyword matching.
        
        Args:
            kb_id: Knowledge base ID
            query: Search query
            filters: Optional filters
            top_k: Number of results
            alpha: Weight for semantic vs keyword (0-1)
            
        Returns:
            Ranked results
        """
        try:
            # Semantic search
            logger.info("Performing semantic search")
            semantic_results = await rag_service.search_relevant_chunks(
                kb_id=kb_id,
                query=query,
                top_k=top_k * 2,
                use_advanced=True,
            )
            
            # Keyword matching score
            logger.info("Calculating keyword scores")
            keywords = set(query.lower().split())
            
            for result in semantic_results:
                text = result.get("payload", {}).get("text", "").lower()
                text_words = set(text.split())
                
                # Keyword overlap score
                keyword_overlap = len(keywords & text_words) / max(len(keywords), 1)
                
                # Combine scores
                semantic_score = result.get("score", 0)
                hybrid_score = (alpha * semantic_score) + ((1 - alpha) * keyword_overlap)
                
                result["hybrid_score"] = hybrid_score
                result["keyword_score"] = keyword_overlap
            
            # Sort by hybrid score
            semantic_results.sort(key=lambda x: x.get("hybrid_score", 0), reverse=True)
            
            logger.info(f"Hybrid search returned {len(semantic_results[:top_k])} results")
            return semantic_results[:top_k]
            
        except Exception as e:
            logger.error(f"Hybrid search failed: {e}")
            # Fallback to semantic only
            return await rag_service.search_relevant_chunks(kb_id, query, top_k)
    
    @staticmethod
    async def faceted_search(
        kb_id: str,
        query: str,
        facets: Dict[str, List[str]],
        top_k: int = 10,
    ) -> Dict[str, Any]:
        """
        Faceted search with filtering.
        
        Args:
            kb_id: Knowledge base ID
            query: Search query
            facets: Facet filters (e.g., {"document_id": ["doc1", "doc2"]})
            top_k: Number of results
            
        Returns:
            Results with facet counts
        """
        try:
            # Search with filters
            results = await rag_service.search_relevant_chunks(
                kb_id=kb_id,
                query=query,
                top_k=top_k * 3,  # Get more for faceting
            )
            
            # Apply facet filters
            if facets:
                filtered_results = []
                for result in results:
                    payload = result.get("payload", {})
                    
                    # Check all facet conditions
                    matches_all = True
                    for facet_key, facet_values in facets.items():
                        if payload.get(facet_key) not in facet_values:
                            matches_all = False
                            break
                    
                    if matches_all:
                        filtered_results.append(result)
                
                results = filtered_results
            
            # Calculate facet counts
            facet_counts = {}
            for result in results:
                payload = result.get("payload", {})
                
                # Count by document
                doc_id = payload.get("document_id", "unknown")
                facet_counts[doc_id] = facet_counts.get(doc_id, 0) + 1
            
            return {
                "results": results[:top_k],
                "total": len(results),
                "facets": {
                    "document_id": [
                        {"value": doc_id, "count": count}
                        for doc_id, count in sorted(
                            facet_counts.items(),
                            key=lambda x: x[1],
                            reverse=True
                        )
                    ]
                }
            }
            
        except Exception as e:
            logger.error(f"Faceted search failed: {e}")
            return {"results": [], "total": 0, "facets": {}}
    
    @staticmethod
    async def temporal_search(
        kb_id: str,
        query: str,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None,
        top_k: int = 10,
    ) -> List[Dict[str, Any]]:
        """
        Search with temporal filtering.
        
        Args:
            kb_id: Knowledge base ID
            query: Search query
            date_from: Start date
            date_to: End date
            top_k: Number of results
            
        Returns:
            Filtered results
        """
        try:
            results = await rag_service.search_relevant_chunks(
                kb_id=kb_id,
                query=query,
                top_k=top_k * 2,
            )
            
            # Filter by date if provided
            if date_from or date_to:
                filtered = []
                for result in results:
                    metadata = result.get("payload", {}).get("metadata", {})
                    created_at = metadata.get("created_at")
                    
                    if created_at:
                        created_date = datetime.fromisoformat(created_at)
                        
                        if date_from and created_date < date_from:
                            continue
                        if date_to and created_date > date_to:
                            continue
                    
                    filtered.append(result)
                
                results = filtered
            
            return results[:top_k]
            
        except Exception as e:
            logger.error(f"Temporal search failed: {e}")
            return []
    
    @staticmethod
    async def multi_kb_search(
        kb_ids: List[str],
        query: str,
        top_k_per_kb: int = 3,
    ) -> Dict[str, List[Dict[str, Any]]]:
        """
        Search across multiple knowledge bases.
        
        Args:
            kb_ids: List of KB IDs
            query: Search query
            top_k_per_kb: Results per KB
            
        Returns:
            Results grouped by KB
        """
        results_by_kb = {}
        
        for kb_id in kb_ids:
            try:
                results = await rag_service.search_relevant_chunks(
                    kb_id=kb_id,
                    query=query,
                    top_k=top_k_per_kb,
                )
                results_by_kb[kb_id] = results
            except Exception as e:
                logger.error(f"Search failed for KB {kb_id}: {e}")
                results_by_kb[kb_id] = []
        
        return results_by_kb


# Global instance
semantic_search = SemanticSearchEngine()

