"""
Qdrant Vector Database Client
High-performance vector storage and retrieval
"""
from typing import List, Dict, Any, Optional
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct,
    Filter,
    FieldCondition,
    MatchValue,
)
import uuid

from app.core.config import settings
from app.core.logger import logger


class QdrantService:
    """Qdrant vector database service."""
    
    def __init__(self):
        """Initialize Qdrant client."""
        try:
            # Only add api_key if it's not empty
            client_kwargs = {
                "host": settings.QDRANT_HOST,
                "port": settings.QDRANT_PORT,
                "timeout": 10,
                "https": False,  # Disable HTTPS for standalone Qdrant
                "prefer_grpc": False,  # Use HTTP REST API
            }
            
            if settings.QDRANT_API_KEY and settings.QDRANT_API_KEY.strip():
                client_kwargs["api_key"] = settings.QDRANT_API_KEY
            
            self.client = QdrantClient(**client_kwargs)
            logger.info(f"Qdrant client initialized: {settings.QDRANT_HOST}:{settings.QDRANT_PORT}")
        except Exception as e:
            logger.error(f"Failed to initialize Qdrant client: {e}")
            logger.warning("Qdrant will be in offline mode - collections will not be created")
            self.client = None
    
    def get_collection_name(self, kb_id: str) -> str:
        """Get collection name for a knowledge base."""
        return f"{settings.QDRANT_COLLECTION_PREFIX}_{kb_id}"
    
    def _ensure_client(self) -> bool:
        """Ensure Qdrant client is connected."""
        if self.client is not None:
            return True
        
        # Try to reconnect
        try:
            logger.info("Attempting to reconnect to Qdrant...")
            
            # Only add api_key if it's not empty
            client_kwargs = {
                "host": settings.QDRANT_HOST,
                "port": settings.QDRANT_PORT,
                "timeout": 5,
                "https": False,  # Disable HTTPS for standalone Qdrant
                "prefer_grpc": False,  # Use HTTP REST API
            }
            
            if settings.QDRANT_API_KEY and settings.QDRANT_API_KEY.strip():
                client_kwargs["api_key"] = settings.QDRANT_API_KEY
            
            self.client = QdrantClient(**client_kwargs)
            logger.info("✅ Reconnected to Qdrant successfully!")
            return True
        except Exception as e:
            logger.error(f"Failed to reconnect to Qdrant: {e}")
            return False
    
    def create_collection(
        self,
        kb_id: str,
        vector_size: int = 768,
        distance: Distance = Distance.COSINE,
    ) -> bool:
        """Create a new collection for a knowledge base."""
        # Try to ensure connection
        if not self._ensure_client():
            logger.warning("Qdrant not available - skipping collection creation")
            return True
        
        collection_name = self.get_collection_name(kb_id)
        
        try:
            collections = self.client.get_collections().collections
            exists = any(c.name == collection_name for c in collections)
            
            if exists:
                logger.warning(f"Collection {collection_name} already exists")
                return True
            
            self.client.create_collection(
                collection_name=collection_name,
                vectors_config=VectorParams(
                    size=vector_size,
                    distance=distance,
                ),
            )
            
            logger.info(f"Created collection: {collection_name}")
            return True
            
        except Exception as e:
            logger.error(f"Error creating collection: {e}")
            logger.warning("Continuing without Qdrant - KB will be created but documents cannot be processed")
            return True  # Return True to allow KB creation even if Qdrant fails
    
    def delete_collection(self, kb_id: str) -> bool:
        """Delete a collection."""
        if not self._ensure_client():
            logger.warning("Qdrant not available - skipping collection deletion")
            return True
        
        collection_name = self.get_collection_name(kb_id)
        
        try:
            self.client.delete_collection(collection_name=collection_name)
            logger.info(f"Deleted collection: {collection_name}")
            return True
        except Exception as e:
            logger.error(f"Error deleting collection: {e}")
            return False
    
    def add_vectors(
        self,
        kb_id: str,
        vectors: List[List[float]],
        payloads: List[Dict[str, Any]],
        ids: Optional[List[str]] = None,
    ) -> List[str]:
        """Add vectors to collection."""
        if not self._ensure_client():
            logger.error("Qdrant not available - cannot add vectors")
            return []
        
        collection_name = self.get_collection_name(kb_id)
        
        if ids is None:
            ids = [str(uuid.uuid4()) for _ in vectors]
        
        points = [
            PointStruct(
                id=id_,
                vector=vector,
                payload=payload,
            )
            for id_, vector, payload in zip(ids, vectors, payloads)
        ]
        
        try:
            self.client.upsert(
                collection_name=collection_name,
                points=points,
            )
            logger.info(f"Added {len(points)} vectors to {collection_name}")
            return ids
        except Exception as e:
            logger.error(f"Error adding vectors: {e}")
            return []
    
    def search_similar(
        self,
        kb_id: str,
        query_vector: List[float],
        top_k: int = 5,
        score_threshold: Optional[float] = None,
        filter_dict: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        """Search for similar vectors."""
        if not self._ensure_client():
            logger.error("Qdrant not available - cannot search")
            return []
        
        collection_name = self.get_collection_name(kb_id)
        
        query_filter = None
        if filter_dict:
            conditions = [
                FieldCondition(
                    key=key,
                    match=MatchValue(value=value),
                )
                for key, value in filter_dict.items()
            ]
            query_filter = Filter(must=conditions)
        
        try:
            results = self.client.search(
                collection_name=collection_name,
                query_vector=query_vector,
                limit=top_k,
                score_threshold=score_threshold,
                query_filter=query_filter,
            )
            
            return [
                {
                    "id": result.id,
                    "score": result.score,
                    "payload": result.payload,
                }
                for result in results
            ]
        except Exception as e:
            logger.error(f"Error searching vectors: {e}")
            return []
    
    def delete_vectors(
        self,
        kb_id: str,
        vector_ids: List[str],
    ) -> bool:
        """Delete vectors from collection."""
        collection_name = self.get_collection_name(kb_id)
        
        try:
            self.client.delete(
                collection_name=collection_name,
                points_selector=vector_ids,
            )
            logger.info(f"Deleted {len(vector_ids)} vectors from {collection_name}")
            return True
        except Exception as e:
            logger.error(f"Error deleting vectors: {e}")
            return False


# Global instance
qdrant_service = QdrantService()

