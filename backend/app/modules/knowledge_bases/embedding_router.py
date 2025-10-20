"""
Smart Embedding Model Router
Automatically selects the best embedding model based on document language and type
"""
from typing import Optional, Dict, Any
from pathlib import Path
import re
from sentence_transformers import SentenceTransformer

from app.core.config import settings
from app.core.logger import logger


class EmbeddingModelConfig:
    """Configuration for an embedding model."""
    
    def __init__(
        self,
        name: str,
        model_path: str,
        dimensions: int,
        languages: list,
        strengths: list,
        max_seq_length: int = 512,
        remote_api: Optional[str] = None,
    ):
        self.name = name
        self.model_path = model_path
        self.dimensions = dimensions
        self.languages = languages  # Language codes: ['ar', 'en', 'zh', ...]
        self.strengths = strengths  # ['legal', 'medical', 'technical', 'general']
        self.max_seq_length = max_seq_length
        self.remote_api = remote_api  # Optional: URL to remote embedding API


class EmbeddingRouter:
    """
    Smart router that selects the best embedding model based on:
    - Document language
    - Document type
    - Content domain
    """
    
    # Available embedding models
    AVAILABLE_MODELS = {
        'e5-large-instruct-ar': EmbeddingModelConfig(
            name='E5-Large-Instruct (Arabic Optimized)',
            model_path='intfloat/multilingual-e5-large-instruct',
            dimensions=1024,
            languages=['ar', 'en', 'fr', 'es'],
            strengths=['general', 'legal', 'technical'],
            max_seq_length=512,
        ),
        'e5-large-multi': EmbeddingModelConfig(
            name='E5-Large (Multilingual)',
            model_path='intfloat/multilingual-e5-large',
            dimensions=1024,
            languages=['ar', 'en', 'zh', 'fr', 'es', 'de', 'ru'],
            strengths=['general'],
            max_seq_length=512,
        ),
        'bge-m3': EmbeddingModelConfig(
            name='BGE-M3 (Long Context)',
            model_path='BAAI/bge-m3',
            dimensions=1024,
            languages=['ar', 'en', 'zh'],
            strengths=['general', 'long_documents'],
            max_seq_length=8192,  # Support very long texts!
        ),
        'bge-large-zh': EmbeddingModelConfig(
            name='BGE-Large-ZH (Chinese Optimized)',
            model_path='BAAI/bge-large-zh-v1.5',
            dimensions=1024,
            languages=['zh', 'en'],
            strengths=['general', 'chinese'],
            max_seq_length=512,
        ),
        'arabic-bert': EmbeddingModelConfig(
            name='Arabic BERT',
            model_path='aubmindlab/bert-base-arabertv2',
            dimensions=768,
            languages=['ar'],
            strengths=['arabic_only'],
            max_seq_length=512,
        ),
        'mpnet-base': EmbeddingModelConfig(
            name='MPNet-Base (Fast, Legacy)',
            model_path='sentence-transformers/paraphrase-multilingual-mpnet-base-v2',
            dimensions=768,
            languages=['ar', 'en', 'zh'],
            strengths=['general', 'fast'],
            max_seq_length=512,
        ),
        # Support for remote embedding servers
        'remote-embedding': EmbeddingModelConfig(
            name='Remote Embedding Server',
            model_path='remote',
            dimensions=1024,
            languages=['ar', 'en', 'zh'],
            strengths=['general'],
            max_seq_length=512,
            remote_api='http://localhost:8080/embed',  # Configure this
        ),
    }
    
    def __init__(self):
        self.loaded_models: Dict[str, SentenceTransformer] = {}
        self.default_model_key = self._determine_default_model()
        logger.info(f"Embedding Router initialized with default model: {self.default_model_key}")
    
    def _determine_default_model(self) -> str:
        """Determine default model from settings or auto-select best available."""
        # Check if user specified a model in settings
        model_path = settings.EMBEDDING_MODEL
        
        # Find matching model
        for key, config in self.AVAILABLE_MODELS.items():
            if config.model_path == model_path:
                return key
        
        # Default: e5-large-instruct for Arabic/English
        return 'e5-large-instruct-ar'
    
    def detect_language(self, text: str) -> str:
        """
        Detect primary language of text.
        
        Returns:
            Language code: 'ar', 'en', 'zh', etc.
        """
        # Simple language detection
        arabic_chars = len(re.findall(r'[\u0600-\u06FF]', text))
        chinese_chars = len(re.findall(r'[\u4e00-\u9fff]', text))
        english_chars = len(re.findall(r'[a-zA-Z]', text))
        
        total_chars = len(text.replace(' ', ''))
        
        if total_chars == 0:
            return 'en'
        
        arabic_ratio = arabic_chars / total_chars
        chinese_ratio = chinese_chars / total_chars
        english_ratio = english_chars / total_chars
        
        if arabic_ratio > 0.3:
            return 'ar'
        elif chinese_ratio > 0.3:
            return 'zh'
        elif english_ratio > 0.5:
            return 'en'
        else:
            return 'en'  # Default
    
    def detect_domain(self, text: str, file_type: str) -> str:
        """
        Detect content domain (legal, medical, technical, etc.).
        
        Args:
            text: Document text
            file_type: File extension
            
        Returns:
            Domain: 'legal', 'medical', 'technical', 'general'
        """
        text_lower = text.lower()
        
        # Legal keywords
        legal_keywords = ['قانون', 'محكمة', 'عقد', 'اتفاقية', 'دستور', 'law', 'court', 'contract']
        legal_count = sum(1 for keyword in legal_keywords if keyword in text_lower)
        
        # Medical keywords
        medical_keywords = ['طب', 'مريض', 'علاج', 'دواء', 'مستشفى', 'medical', 'patient', 'treatment']
        medical_count = sum(1 for keyword in medical_keywords if keyword in text_lower)
        
        # Technical keywords
        technical_keywords = ['برمجة', 'تطوير', 'خوارزمية', 'تقنية', 'programming', 'algorithm', 'software']
        technical_count = sum(1 for keyword in technical_keywords if keyword in text_lower)
        
        if legal_count > 5:
            return 'legal'
        elif medical_count > 5:
            return 'medical'
        elif technical_count > 5:
            return 'technical'
        else:
            return 'general'
    
    def select_best_model(
        self,
        language: Optional[str] = None,
        domain: Optional[str] = None,
        text_length: Optional[int] = None,
        file_type: Optional[str] = None,
    ) -> str:
        """
        Select the best embedding model based on document characteristics.
        
        Args:
            language: Document language ('ar', 'en', 'zh', etc.)
            domain: Content domain ('legal', 'medical', 'technical', 'general')
            text_length: Average text length (for long document detection)
            file_type: File extension
            
        Returns:
            Model key from AVAILABLE_MODELS
        """
        scores = {}
        
        for key, config in self.AVAILABLE_MODELS.items():
            score = 0
            
            # Language match (highest priority)
            if language and language in config.languages:
                score += 100
                # Bonus for primary language
                if language == 'ar' and 'ar' in config.name.lower():
                    score += 50
                elif language == 'zh' and 'zh' in config.name.lower():
                    score += 50
            
            # Domain match
            if domain and domain in config.strengths:
                score += 30
            
            # Long document support
            if text_length and text_length > 1000:
                if config.max_seq_length >= 8192:
                    score += 40  # Prefer BGE-M3 for long texts
            
            # General models get base score
            if 'general' in config.strengths:
                score += 10
            
            scores[key] = score
        
        # Select model with highest score
        if not scores:
            return self.default_model_key
        
        best_model = max(scores.items(), key=lambda x: x[1])[0]
        
        logger.info(
            f"Selected model: {best_model} "
            f"(language={language}, domain={domain}, scores={scores})"
        )
        
        return best_model
    
    def get_model(self, model_key: Optional[str] = None) -> SentenceTransformer:
        """
        Get or load an embedding model.
        
        Args:
            model_key: Model key from AVAILABLE_MODELS. If None, use default.
            
        Returns:
            Loaded SentenceTransformer model
        """
        if model_key is None:
            model_key = self.default_model_key
        
        # Check if model already loaded
        if model_key in self.loaded_models:
            return self.loaded_models[model_key]
        
        # Load model
        config = self.AVAILABLE_MODELS.get(model_key)
        if not config:
            logger.warning(f"Model {model_key} not found, using default")
            model_key = self.default_model_key
            config = self.AVAILABLE_MODELS[model_key]
        
        # Check if remote API
        if config.remote_api:
            logger.error("Remote embedding APIs not yet implemented")
            # TODO: Implement remote API support
            raise NotImplementedError("Remote embedding APIs coming soon!")
        
        try:
            logger.info(f"Loading embedding model: {config.name} ({config.model_path})")
            model = SentenceTransformer(config.model_path)
            self.loaded_models[model_key] = model
            logger.info(f"✅ Model loaded successfully: {config.name}")
            return model
        except Exception as e:
            logger.error(f"Failed to load model {config.name}: {e}")
            # Fallback to default
            if model_key != self.default_model_key:
                logger.info(f"Falling back to default model")
                return self.get_model(self.default_model_key)
            raise
    
    def get_model_dimensions(self, model_key: Optional[str] = None) -> int:
        """Get dimensions for a model."""
        if model_key is None:
            model_key = self.default_model_key
        config = self.AVAILABLE_MODELS.get(model_key, self.AVAILABLE_MODELS[self.default_model_key])
        return config.dimensions
    
    def auto_select_and_embed(
        self,
        texts: list,
        language: Optional[str] = None,
        domain: Optional[str] = None,
        file_type: Optional[str] = None,
    ) -> tuple:
        """
        Automatically select best model and generate embeddings.
        
        Args:
            texts: List of texts to embed
            language: Optional language hint
            domain: Optional domain hint
            file_type: Optional file type hint
            
        Returns:
            Tuple of (embeddings, model_key_used)
        """
        # Auto-detect if not provided
        if not language and texts:
            language = self.detect_language(texts[0])
        
        if not domain and texts:
            domain = self.detect_domain(texts[0], file_type or '')
        
        # Calculate average text length
        avg_length = sum(len(t) for t in texts) / len(texts) if texts else 0
        
        # Select best model
        model_key = self.select_best_model(
            language=language,
            domain=domain,
            text_length=avg_length,
            file_type=file_type,
        )
        
        # Get model and generate embeddings
        model = self.get_model(model_key)
        
        # Add instruction prefix for e5-large-instruct
        if 'e5-large-instruct' in model_key:
            texts = [f"query: {text}" for text in texts]
        
        embeddings = model.encode(texts, convert_to_tensor=False, show_progress_bar=False)
        
        return embeddings, model_key


# Global instance
embedding_router = EmbeddingRouter()

