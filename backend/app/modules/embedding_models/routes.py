"""
Embedding Models - API Routes
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import List, Optional

from app.core.database import get_db
from app.core.deps import get_current_active_user
from app.modules.auth.models import User
from app.modules.embedding_models.models import EmbeddingModelType
from app.modules.embedding_models.schemas import (
    EmbeddingModelCreate,
    EmbeddingModelUpdate,
    EmbeddingModelResponse,
    EmbeddingModelTestRequest,
    EmbeddingModelTestResponse,
    RecommendedEmbeddingModel,
)
from app.modules.embedding_models.smart_selector import smart_selector
from app.modules.embedding_models.auto_installer import auto_installer
from app.modules.embedding_models.service import embedding_model_service


router = APIRouter(prefix="/embedding-models", tags=["Embedding Models"])


@router.get("/recommended", response_model=List[RecommendedEmbeddingModel])
async def get_recommended_models(
    model_type: Optional[EmbeddingModelType] = Query(None),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """
    Get list of recommended embedding models.
    """
    return embedding_model_service.get_recommended_models(db, model_type)


@router.post("/", response_model=EmbeddingModelResponse, status_code=201)
async def create_embedding_model(
    model_data: EmbeddingModelCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """
    Create a new embedding model.
    """
    return await embedding_model_service.create_embedding_model(db, model_data)


@router.get("/", response_model=List[EmbeddingModelResponse])
async def list_embedding_models(
    model_type: Optional[EmbeddingModelType] = Query(None),
    is_active: Optional[bool] = Query(None),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """
    List all embedding models.
    """
    return embedding_model_service.list_embedding_models(db, model_type, is_active)


@router.get("/{model_id}", response_model=EmbeddingModelResponse)
async def get_embedding_model(
    model_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """
    Get a specific embedding model.
    """
    return embedding_model_service.get_embedding_model(db, model_id)


@router.get("/default/current", response_model=Optional[EmbeddingModelResponse])
async def get_default_model(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """
    Get the default embedding model.
    """
    return embedding_model_service.get_default_model(db)


@router.put("/{model_id}", response_model=EmbeddingModelResponse)
async def update_embedding_model(
    model_id: str,
    model_data: EmbeddingModelUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """
    Update an embedding model.
    """
    return await embedding_model_service.update_embedding_model(db, model_id, model_data)


@router.delete("/{model_id}")
async def delete_embedding_model(
    model_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """
    Delete an embedding model.
    """
    return await embedding_model_service.delete_embedding_model(db, model_id)


@router.post("/{model_id}/set-default", response_model=EmbeddingModelResponse)
async def set_default_model(
    model_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """
    Set a model as the default embedding model.
    """
    return await embedding_model_service.set_default_model(db, model_id)


@router.post("/{model_id}/test", response_model=EmbeddingModelTestResponse)
async def test_embedding_model(
    model_id: str,
    request: EmbeddingModelTestRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """
    Test an embedding model with sample text.
    """
    return await embedding_model_service.test_embedding_model(db, model_id, request.text)

@router.post("/smart-select")
async def smart_select_model(
    file_path: str,
    detected_language: str = "en",
    file_size_mb: float = 0,
    is_ocr_required: bool = False,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Smart model selection based on file context."""
    try:
        # Get available models
        available_models = embedding_model_service.list_embedding_models(db)
        
        # Get recommendations
        recommendations = smart_selector.get_model_recommendations_for_file(
            file_path=file_path,
            detected_language=detected_language,
            file_size_mb=file_size_mb,
            is_ocr_required=is_ocr_required,
            available_models=available_models
        )
        
        return recommendations
        
    except Exception as e:
        logger.error(f"Error in smart model selection: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/recommend-for-context")
async def recommend_models_for_context(
    file_type: str,
    detected_language: str,
    top_n: int = 3,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Get model recommendations for specific context."""
    try:
        available_models = embedding_model_service.list_embedding_models(db)
        
        recommendations = smart_selector.get_recommended_models_for_context(
            file_type=file_type,
            detected_language=detected_language,
            available_models=available_models,
            top_n=top_n
        )
        
        return {
            "file_type": file_type,
            "detected_language": detected_language,
            "recommendations": [
                {
                    "model": {
                        "id": model.id,
                        "name": model.name,
                        "display_name": model.display_name,
                        "model_type": model.model_type,
                        "dimensions": model.dimensions,
                        "quality_rating": model.quality_rating,
                        "speed_rating": model.speed_rating
                    },
                    "score": score
                }
                for model, score in recommendations
            ]
        }
        
    except Exception as e:
        logger.error(f"Error getting context recommendations: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/auto-install")
async def auto_install_essential_models(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Auto-install all essential embedding models."""
    try:
        result = await auto_installer.install_essential_models(db)
        return result
    except Exception as e:
        logger.error(f"Error in auto-installation: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/installation-status")
async def get_installation_status(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Get installation status of essential models."""
    try:
        status = auto_installer.get_installation_status(db)
        return status
    except Exception as e:
        logger.error(f"Error getting installation status: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/check-and-install-missing")
async def check_and_install_missing_models(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Check for missing essential models and install them."""
    try:
        result = await auto_installer.check_and_install_missing_models(db)
        return result
    except Exception as e:
        logger.error(f"Error checking and installing missing models: {e}")
        raise HTTPException(status_code=500, detail=str(e))

