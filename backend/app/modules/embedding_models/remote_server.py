"""
Remote Embedding Server
خادم API مخصص لاستضافة نماذج المعالجة على كمبيوتر قوي
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional
import uvicorn
from sentence_transformers import SentenceTransformer
import asyncio
import threading
import time
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Remote Embedding Server", version="1.0.0")

# Global model cache
loaded_models = {}

class EmbeddingRequest(BaseModel):
    texts: List[str]
    model_name: str
    normalize: bool = True

class EmbeddingResponse(BaseModel):
    embeddings: List[List[float]]
    model_name: str
    dimensions: int
    processing_time: float

class ModelInfo(BaseModel):
    name: str
    display_name: str
    dimensions: int
    max_sequence_length: int
    supported_languages: List[str]
    size_mb: int
    is_loaded: bool

def load_model_async(model_path: str):
    """Load model in background thread"""
    def load():
        try:
            logger.info(f"Loading model: {model_path}")
            model = SentenceTransformer(model_path)
            loaded_models[model_path] = model
            logger.info(f"Successfully loaded model: {model_path}")
        except Exception as e:
            logger.error(f"Failed to load model {model_path}: {e}")
    
    thread = threading.Thread(target=load, daemon=True)
    thread.start()

@app.get("/")
async def root():
    return {"message": "Remote Embedding Server is running!", "version": "1.0.0"}

@app.get("/models", response_model=List[ModelInfo])
async def list_models():
    """List available models"""
    models = [
        ModelInfo(
            name="e5-large-instruct",
            display_name="E5-Large-Instruct",
            dimensions=1024,
            max_sequence_length=512,
            supported_languages=["ar", "en", "fr", "es", "de", "ru"],
            size_mb=2240,
            is_loaded=loaded_models.get("intfloat/multilingual-e5-large-instruct") is not None
        ),
        ModelInfo(
            name="e5-large",
            display_name="E5-Large",
            dimensions=1024,
            max_sequence_length=512,
            supported_languages=["ar", "en", "fr", "es", "de", "ru"],
            size_mb=2240,
            is_loaded=loaded_models.get("intfloat/multilingual-e5-large") is not None
        ),
        ModelInfo(
            name="bge-m3",
            display_name="BGE-M3",
            dimensions=1024,
            max_sequence_length=8192,
            supported_languages=["ar", "en"],
            size_mb=2270,
            is_loaded=loaded_models.get("BAAI/bge-m3") is not None
        ),
        ModelInfo(
            name="arabic-bert",
            display_name="Arabic BERT",
            dimensions=768,
            max_sequence_length=512,
            supported_languages=["ar"],
            size_mb=540,
            is_loaded=loaded_models.get("aubmindlab/bert-base-arabertv2") is not None
        ),
        ModelInfo(
            name="mpnet-base",
            display_name="MPNet-Base",
            dimensions=768,
            max_sequence_length=512,
            supported_languages=["ar", "en"],
            size_mb=420,
            is_loaded=loaded_models.get("sentence-transformers/paraphrase-multilingual-mpnet-base-v2") is not None
        ),
    ]
    return models

@app.post("/load/{model_name}")
async def load_model(model_name: str):
    """Load a specific model"""
    model_mapping = {
        "e5-large-instruct": "intfloat/multilingual-e5-large-instruct",
        "e5-large": "intfloat/multilingual-e5-large",
        "bge-m3": "BAAI/bge-m3",
        "arabic-bert": "aubmindlab/bert-base-arabertv2",
        "mpnet-base": "sentence-transformers/paraphrase-multilingual-mpnet-base-v2"
    }
    
    if model_name not in model_mapping:
        raise HTTPException(status_code=404, detail="Model not found")
    
    model_path = model_mapping[model_name]
    
    if model_path in loaded_models:
        return {"message": f"Model {model_name} is already loaded", "status": "loaded"}
    
    # Load model in background
    load_model_async(model_path)
    
    return {"message": f"Loading model {model_name}...", "status": "loading"}

@app.post("/embed", response_model=EmbeddingResponse)
async def get_embeddings(request: EmbeddingRequest):
    """Get embeddings for texts"""
    model_mapping = {
        "e5-large-instruct": "intfloat/multilingual-e5-large-instruct",
        "e5-large": "intfloat/multilingual-e5-large",
        "bge-m3": "BAAI/bge-m3",
        "arabic-bert": "aubmindlab/bert-base-arabertv2",
        "mpnet-base": "sentence-transformers/paraphrase-multilingual-mpnet-base-v2"
    }
    
    if request.model_name not in model_mapping:
        raise HTTPException(status_code=404, detail="Model not found")
    
    model_path = model_mapping[request.model_name]
    
    if model_path not in loaded_models:
        raise HTTPException(status_code=400, detail="Model not loaded. Please load it first.")
    
    try:
        start_time = time.time()
        
        model = loaded_models[model_path]
        embeddings = model.encode(request.texts, normalize_embeddings=request.normalize)
        
        processing_time = time.time() - start_time
        
        return EmbeddingResponse(
            embeddings=embeddings.tolist(),
            model_name=request.model_name,
            dimensions=len(embeddings[0]),
            processing_time=processing_time
        )
        
    except Exception as e:
        logger.error(f"Error generating embeddings: {e}")
        raise HTTPException(status_code=500, detail=f"Error generating embeddings: {str(e)}")

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "loaded_models": list(loaded_models.keys()),
        "timestamp": time.time()
    }

if __name__ == "__main__":
    # Load default models on startup
    default_models = [
        "intfloat/multilingual-e5-large-instruct",
        "sentence-transformers/paraphrase-multilingual-mpnet-base-v2"
    ]
    
    for model_path in default_models:
        load_model_async(model_path)
    
    uvicorn.run(
        app, 
        host="0.0.0.0", 
        port=8001,
        log_level="info"
    )
