"""
Embedding Models - Business Logic Service
"""
from typing import List, Optional
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
import time

from app.modules.embedding_models.models import (
    EmbeddingModel,
    EmbeddingModelType,
    EmbeddingModelStatus,
)
from app.modules.embedding_models.schemas import (
    EmbeddingModelCreate,
    EmbeddingModelUpdate,
    RecommendedEmbeddingModel,
    EmbeddingModelTestResponse,
)
from app.core.logger import logger


class EmbeddingModelService:
    """Service for managing embedding models."""
    
    # Essential embedding models - الأفضل والأقوى فقط (3 نماذج أساسية)
    RECOMMENDED_MODELS = [
        RecommendedEmbeddingModel(
            name="e5-large-instruct",
            display_name="🏆 النموذج الرئيسي (الأفضل)",
            description="⭐ النموذج الأقوى والأفضل! يدعم العربية والإنجليزية و100+ لغة أخرى بدقة عالية جداً. يفهم التعليمات والسياق بشكل ممتاز. الخيار الأمثل لجميع الاستخدامات.",
            model_type=EmbeddingModelType.MULTILINGUAL,
            model_path="intfloat/multilingual-e5-large-instruct",
            dimensions=1024,
            max_sequence_length=512,
            supported_languages=["ar", "en", "fr", "es", "de", "ru", "it", "pt", "zh", "ja", "ko"],
            strengths=["general", "legal", "technical", "instruction_following", "multilingual"],
            size_mb=2240,
            speed_rating=4,
            quality_rating=5,
            recommended_for=["main", "best_quality", "multilingual", "arabic", "english"],
        ),
        RecommendedEmbeddingModel(
            name="bge-m3",
            display_name="📚 للنصوص الطويلة",
            description="📖 متخصص في النصوص الطويلة جداً (حتى 8192 كلمة). مثالي للكتب، الأبحاث، والمستندات الطويلة. يدعم البحث الهجين.",
            model_type=EmbeddingModelType.LONG_CONTEXT,
            model_path="BAAI/bge-m3",
            dimensions=1024,
            max_sequence_length=8192,
            supported_languages=["ar", "en", "fr", "es", "de", "ru"],
            strengths=["long_documents", "hybrid_search", "multi_vector", "research"],
            size_mb=2270,
            speed_rating=3,
            quality_rating=5,
            recommended_for=["long_documents", "books", "research_papers", "pdfs"],
        ),
        RecommendedEmbeddingModel(
            name="multilingual-e5-small",
            display_name="⚡ سريع وخفيف",
            description="🚀 نموذج سريع وخفيف. مناسب للأجهزة محدودة الموارد أو عند الحاجة لسرعة عالية. يدعم العربية والإنجليزية بجودة ممتازة.",
            model_type=EmbeddingModelType.FAST,
            model_path="intfloat/multilingual-e5-small",
            dimensions=384,
            max_sequence_length=512,
            supported_languages=["ar", "en", "fr", "es", "de", "ru", "it", "pt", "zh", "ja", "ko"],
            strengths=["fast", "small_size", "multilingual", "efficient"],
            size_mb=280,
            speed_rating=5,
            quality_rating=4,
            recommended_for=["fast", "low_resources", "multilingual", "efficient"],
        ),
    ]
    
    @staticmethod
    def _download_model_async(model_path: str):
        """Download model asynchronously in background."""
        import asyncio
        import threading
        
        def download_model():
            try:
                from sentence_transformers import SentenceTransformer
                logger.info(f"Downloading model: {model_path}")
                # This will download the model if not already cached
                SentenceTransformer(model_path)
                logger.info(f"Successfully downloaded model: {model_path}")
            except Exception as e:
                logger.error(f"Failed to download model {model_path}: {e}")
        
        # Run in background thread
        thread = threading.Thread(target=download_model, daemon=True)
        thread.start()
    
    @staticmethod
    def get_recommended_models(
        db: Session,
        model_type: Optional[EmbeddingModelType] = None,
    ) -> List[RecommendedEmbeddingModel]:
        """
        Get list of recommended embedding models.
        
        Args:
            db: Database session
            model_type: Optional filter by type
            
        Returns:
            List of recommended models with is_installed status
        """
        # Get installed models
        installed_models = db.query(EmbeddingModel).all()
        installed_paths = {model.model_path for model in installed_models}
        
        # Filter and mark installed
        recommended = []
        for model in EmbeddingModelService.RECOMMENDED_MODELS:
            if model_type and model.model_type != model_type:
                continue
            
            model.is_installed = model.model_path in installed_paths
            recommended.append(model)
        
        return recommended
    
    @staticmethod
    async def create_embedding_model(
        db: Session,
        model_data: EmbeddingModelCreate,
    ) -> EmbeddingModel:
        """Create a new embedding model."""
        # Check if model with same path already exists
        existing = db.query(EmbeddingModel).filter(
            EmbeddingModel.model_path == model_data.model_path
        ).first()
        
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"نموذج بنفس المسار موجود بالفعل: {model_data.model_path}",
            )
        
        # Create model
        model = EmbeddingModel(**model_data.model_dump())
        
        # If this is the first model or user wants it as active, activate it
        models_count = db.query(EmbeddingModel).count()
        if models_count == 0:
            model.is_active = True
            model.is_default = True
        
        db.add(model)
        db.commit()
        db.refresh(model)
        
        # Try to download the model in background
        try:
            EmbeddingModelService._download_model_async(model.model_path)
            logger.info(f"Started downloading model: {model.display_name}")
        except Exception as e:
            logger.warning(f"Failed to start model download: {e}")
        
        logger.info(f"Created embedding model: {model.display_name}")
        return model
    
    @staticmethod
    def list_embedding_models(
        db: Session,
        model_type: Optional[EmbeddingModelType] = None,
        is_active: Optional[bool] = None,
    ) -> List[EmbeddingModel]:
        """List embedding models."""
        query = db.query(EmbeddingModel)
        
        if model_type:
            query = query.filter(EmbeddingModel.model_type == model_type)
        
        if is_active is not None:
            query = query.filter(EmbeddingModel.is_active == is_active)
        
        return query.order_by(EmbeddingModel.order_index, EmbeddingModel.created_at).all()
    
    @staticmethod
    def get_embedding_model(db: Session, model_id: str) -> EmbeddingModel:
        """Get a specific embedding model."""
        model = db.query(EmbeddingModel).filter(EmbeddingModel.id == model_id).first()
        if not model:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="النموذج غير موجود",
            )
        return model
    
    @staticmethod
    def get_default_model(db: Session) -> Optional[EmbeddingModel]:
        """Get the default embedding model."""
        return db.query(EmbeddingModel).filter(
            EmbeddingModel.is_default == True
        ).first()
    
    @staticmethod
    async def update_embedding_model(
        db: Session,
        model_id: str,
        model_data: EmbeddingModelUpdate,
    ) -> EmbeddingModel:
        """Update an embedding model."""
        model = EmbeddingModelService.get_embedding_model(db, model_id)
        
        # Update fields
        for field, value in model_data.model_dump(exclude_unset=True).items():
            setattr(model, field, value)
        
        db.commit()
        db.refresh(model)
        
        logger.info(f"Updated embedding model: {model.display_name}")
        return model
    
    @staticmethod
    async def delete_embedding_model(db: Session, model_id: str) -> dict:
        """Delete an embedding model."""
        model = EmbeddingModelService.get_embedding_model(db, model_id)
        
        if model.is_default:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="لا يمكن حذف النموذج الافتراضي. اختر نموذجاً افتراضياً آخر أولاً.",
            )
        
        db.delete(model)
        db.commit()
        
        logger.info(f"Deleted embedding model: {model.display_name}")
        return {"message": "تم حذف النموذج بنجاح"}
    
    @staticmethod
    async def set_default_model(db: Session, model_id: str) -> EmbeddingModel:
        """Set a model as default."""
        model = EmbeddingModelService.get_embedding_model(db, model_id)
        
        # Remove default from all models
        db.query(EmbeddingModel).update({"is_default": False})
        
        # Set new default
        model.is_default = True
        model.is_active = True
        
        db.commit()
        db.refresh(model)
        
        logger.info(f"Set default embedding model: {model.display_name}")
        return model
    
    @staticmethod
    async def test_embedding_model(
        db: Session,
        model_id: str,
        text: str,
    ) -> EmbeddingModelTestResponse:
        """Test an embedding model."""
        model = EmbeddingModelService.get_embedding_model(db, model_id)
        
        try:
            start_time = time.time()
            
            # Try to load and test the model
            if model.remote_api_url:
                # Test remote API
                import httpx
                
                async with httpx.AsyncClient() as client:
                    response = await client.post(
                        f"{model.remote_api_url}/embed",
                        json={
                            "texts": [text],
                            "model_name": model.name,
                            "normalize": True
                        },
                        timeout=30.0
                    )
                    
                    if response.status_code == 200:
                        data = response.json()
                        processing_time = (time.time() - start_time) * 1000
                        
                        # Update model status
                        if model.status != EmbeddingModelStatus.READY:
                            model.status = EmbeddingModelStatus.READY
                            db.commit()
                        
                        return EmbeddingModelTestResponse(
                            success=True,
                            model_id=model.id,
                            model_name=model.display_name,
                            dimensions=data.get("dimensions", 0),
                            embedding_sample=data.get("embeddings", [[]])[0][:10],
                            processing_time_ms=processing_time,
                            message=f"✅ النموذج البعيد يعمل بشكل صحيح! (أبعاد: {data.get('dimensions', 0)}, وقت: {processing_time:.0f}ms)",
                        )
                    else:
                        raise Exception(f"Remote API error: {response.status_code}")
            else:
                # Load using SentenceTransformer
                from sentence_transformers import SentenceTransformer
                
                logger.info(f"Testing model: {model.model_path}")
                embedder = SentenceTransformer(model.model_path)
                
                # Generate embedding
                embedding = embedder.encode([text], convert_to_tensor=False)[0]
                
                # Calculate time
                processing_time = (time.time() - start_time) * 1000
                
                # Update model status
                if model.status != EmbeddingModelStatus.READY:
                    model.status = EmbeddingModelStatus.READY
                    db.commit()
                
                return EmbeddingModelTestResponse(
                    success=True,
                    model_id=model.id,
                    model_name=model.display_name,
                    dimensions=len(embedding),
                    embedding_sample=embedding[:10].tolist(),
                    processing_time_ms=processing_time,
                    message=f"✅ النموذج يعمل بشكل صحيح! (أبعاد: {len(embedding)}, وقت: {processing_time:.0f}ms)",
                )
        
        except Exception as e:
            logger.error(f"Failed to test model {model.display_name}: {e}")
            
            # Update model status
            model.status = EmbeddingModelStatus.FAILED
            db.commit()
            
            return EmbeddingModelTestResponse(
                success=False,
                model_id=model.id,
                model_name=model.display_name,
                dimensions=0,
                processing_time_ms=0,
                message=f"❌ فشل اختبار النموذج: {str(e)}",
            )


# Service instance
embedding_model_service = EmbeddingModelService()

