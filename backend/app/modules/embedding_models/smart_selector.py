"""
Smart Embedding Model Selector
نظام اختيار ذكي لنماذج المعالجة حسب نوع الملف واللغة
"""

from typing import Dict, List, Optional, Tuple
from enum import Enum
import logging

from .models import EmbeddingModel, EmbeddingModelType
from .schemas import RecommendedEmbeddingModel

logger = logging.getLogger(__name__)

class FileType(Enum):
    """File type categories"""
    TEXT = "text"
    PDF = "pdf"
    OFFICE = "office"
    DATA = "data"
    IMAGE = "image"
    UNKNOWN = "unknown"

class SmartModelSelector:
    """
    Smart selector for embedding models based on file type and language
    اختيار ذكي لنماذج المعالجة حسب نوع الملف واللغة
    """
    
    def __init__(self):
        # File type to model type mapping
        self.file_type_mapping = {
            FileType.TEXT: [EmbeddingModelType.MULTILINGUAL, EmbeddingModelType.ARABIC_SPECIALIZED, EmbeddingModelType.FAST],
            FileType.PDF: [EmbeddingModelType.MULTILINGUAL, EmbeddingModelType.LONG_CONTEXT, EmbeddingModelType.ARABIC_SPECIALIZED],
            FileType.OFFICE: [EmbeddingModelType.MULTILINGUAL, EmbeddingModelType.ARABIC_SPECIALIZED, EmbeddingModelType.FAST],
            FileType.DATA: [EmbeddingModelType.MULTILINGUAL, EmbeddingModelType.FAST],
            FileType.IMAGE: [EmbeddingModelType.MULTILINGUAL, EmbeddingModelType.ARABIC_SPECIALIZED],
            FileType.UNKNOWN: [EmbeddingModelType.MULTILINGUAL, EmbeddingModelType.FAST]
        }
        
        # Language priority mapping
        self.language_priority = {
            'ar': ['arabic_only', 'multilingual', 'balanced'],
            'en': ['english_only', 'multilingual', 'balanced'],
            'fr': ['multilingual', 'balanced'],
            'es': ['multilingual', 'balanced'],
            'de': ['multilingual', 'balanced'],
            'ru': ['multilingual', 'balanced'],
            'zh': ['multilingual', 'balanced'],
            'ja': ['multilingual', 'balanced'],
            'ko': ['multilingual', 'balanced'],
            'default': ['multilingual', 'balanced', 'fast']
        }
        
        # Model quality scores
        self.quality_scores = {
            'e5-large-instruct': 10,
            'e5-large': 9,
            'bge-m3': 9,
            'arabic-sentence-bert': 8,
            'multilingual-e5-base': 7,
            'bge-large-en': 8,
            'arabic-bert': 7,
            'multilingual-e5-small': 6,
            'mpnet-base': 5
        }
    
    def select_best_model(
        self,
        available_models: List[EmbeddingModel],
        file_type: str,
        detected_language: str,
        file_size_mb: float = 0,
        is_ocr_required: bool = False
    ) -> Optional[EmbeddingModel]:
        """
        Select the best embedding model based on context
        اختيار أفضل نموذج معالجة حسب السياق
        """
        try:
            if not available_models:
                logger.warning("No models available for selection")
                return None
            
            # Determine file type category
            file_category = self._categorize_file_type(file_type)
            
            # Get language preferences
            language_prefs = self.language_priority.get(detected_language, self.language_priority['default'])
            
            # Filter models by file type compatibility
            compatible_models = self._filter_by_file_type(available_models, file_category)
            
            if not compatible_models:
                logger.warning(f"No compatible models for file type: {file_type}")
                return None
            
            # Score models based on multiple criteria
            scored_models = []
            for model in compatible_models:
                score = self._calculate_model_score(
                    model, file_category, detected_language, 
                    language_prefs, file_size_mb, is_ocr_required
                )
                scored_models.append((model, score))
            
            # Sort by score (highest first)
            scored_models.sort(key=lambda x: x[1], reverse=True)
            
            best_model = scored_models[0][0]
            best_score = scored_models[0][1]
            
            logger.info(f"Selected model: {best_model.display_name} (score: {best_score:.2f})")
            return best_model
            
        except Exception as e:
            logger.error(f"Error selecting model: {e}")
            return None
    
    def _categorize_file_type(self, file_type: str) -> FileType:
        """Categorize file type into broader categories"""
        file_type = file_type.lower()
        
        if file_type in ['.txt', '.md', '.rtf']:
            return FileType.TEXT
        elif file_type == '.pdf':
            return FileType.PDF
        elif file_type in ['.docx', '.doc', '.pptx', '.ppt', '.xlsx', '.xls']:
            return FileType.OFFICE
        elif file_type in ['.json', '.csv', '.xml', '.html']:
            return FileType.DATA
        elif file_type in ['.png', '.jpg', '.jpeg', '.tiff', '.bmp']:
            return FileType.IMAGE
        else:
            return FileType.UNKNOWN
    
    def _filter_by_file_type(self, models: List[EmbeddingModel], file_category: FileType) -> List[EmbeddingModel]:
        """Filter models by file type compatibility"""
        compatible_types = self.file_type_mapping.get(file_category, [])
        
        compatible_models = []
        for model in models:
            if model.model_type in compatible_types:
                compatible_models.append(model)
        
        return compatible_models
    
    def _calculate_model_score(
        self,
        model: EmbeddingModel,
        file_category: FileType,
        detected_language: str,
        language_prefs: List[str],
        file_size_mb: float,
        is_ocr_required: bool
    ) -> float:
        """Calculate model score based on multiple criteria"""
        score = 0.0
        
        # Base quality score
        quality_score = self.quality_scores.get(model.name, 5)
        score += quality_score * 0.3
        
        # Language compatibility
        if detected_language in model.supported_languages:
            score += 10
        elif 'multilingual' in model.strengths:
            score += 5
        
        # Language preference matching
        for i, pref in enumerate(language_prefs):
            if pref in model.strengths:
                score += (len(language_prefs) - i) * 2
        
        # File type optimization
        if file_category == FileType.PDF and 'long_documents' in model.strengths:
            score += 5
        elif file_category == FileType.IMAGE and 'multilingual' in model.strengths:
            score += 3
        elif file_category == FileType.DATA and 'fast' in model.strengths:
            score += 2
        
        # Size considerations
        if file_size_mb > 50 and 'long_documents' in model.strengths:
            score += 3
        elif file_size_mb < 5 and 'fast' in model.strengths:
            score += 2
        
        # OCR considerations
        if is_ocr_required and 'multilingual' in model.strengths:
            score += 2
        
        # Model status
        if model.is_active:
            score += 5
        if model.is_default:
            score += 3
        
        # Speed vs Quality balance
        if model.speed_rating >= 4 and model.quality_rating >= 4:
            score += 3
        elif model.speed_rating >= 3 and model.quality_rating >= 3:
            score += 2
        
        return score
    
    def get_recommended_models_for_context(
        self,
        file_type: str,
        detected_language: str,
        available_models: List[EmbeddingModel],
        top_n: int = 3
    ) -> List[Tuple[EmbeddingModel, float]]:
        """
        Get top N recommended models for specific context
        الحصول على أفضل N نماذج موصى بها لسياق محدد
        """
        try:
            file_category = self._categorize_file_type(file_type)
            language_prefs = self.language_priority.get(detected_language, self.language_priority['default'])
            
            compatible_models = self._filter_by_file_type(available_models, file_category)
            
            if not compatible_models:
                return []
            
            # Score all compatible models
            scored_models = []
            for model in compatible_models:
                score = self._calculate_model_score(
                    model, file_category, detected_language, 
                    language_prefs, 0, False
                )
                scored_models.append((model, score))
            
            # Sort and return top N
            scored_models.sort(key=lambda x: x[1], reverse=True)
            return scored_models[:top_n]
            
        except Exception as e:
            logger.error(f"Error getting recommended models: {e}")
            return []
    
    def get_model_recommendations_for_file(
        self,
        file_path: str,
        detected_language: str,
        file_size_mb: float = 0,
        is_ocr_required: bool = False,
        available_models: List[EmbeddingModel] = None
    ) -> Dict[str, any]:
        """
        Get comprehensive model recommendations for a specific file
        الحصول على توصيات شاملة للنماذج لملف محدد
        """
        try:
            from pathlib import Path
            
            file_extension = Path(file_path).suffix.lower()
            file_category = self._categorize_file_type(file_extension)
            
            recommendations = {
                'file_path': file_path,
                'file_type': file_extension,
                'file_category': file_category.value,
                'detected_language': detected_language,
                'file_size_mb': file_size_mb,
                'is_ocr_required': is_ocr_required,
                'recommended_model': None,
                'alternative_models': [],
                'reasoning': []
            }
            
            if not available_models:
                recommendations['reasoning'].append("No models available")
                return recommendations
            
            # Get best model
            best_model = self.select_best_model(
                available_models, file_extension, detected_language, 
                file_size_mb, is_ocr_required
            )
            
            if best_model:
                recommendations['recommended_model'] = {
                    'id': best_model.id,
                    'name': best_model.name,
                    'display_name': best_model.display_name,
                    'model_type': best_model.model_type,
                    'dimensions': best_model.dimensions,
                    'quality_rating': best_model.quality_rating,
                    'speed_rating': best_model.speed_rating
                }
                
                # Add reasoning
                if detected_language in best_model.supported_languages:
                    recommendations['reasoning'].append(f"Supports {detected_language} language")
                
                if file_category == FileType.PDF and 'long_documents' in best_model.strengths:
                    recommendations['reasoning'].append("Optimized for long documents (PDF)")
                
                if is_ocr_required and 'multilingual' in best_model.strengths:
                    recommendations['reasoning'].append("Good for OCR content")
                
                if best_model.is_default:
                    recommendations['reasoning'].append("Currently set as default")
            
            # Get alternative models
            alternatives = self.get_recommended_models_for_context(
                file_extension, detected_language, available_models, 3
            )
            
            for model, score in alternatives:
                if model.id != best_model.id:
                    recommendations['alternative_models'].append({
                        'id': model.id,
                        'name': model.name,
                        'display_name': model.display_name,
                        'score': score,
                        'model_type': model.model_type
                    })
            
            return recommendations
            
        except Exception as e:
            logger.error(f"Error getting model recommendations: {e}")
            return {
                'file_path': file_path,
                'error': str(e),
                'recommended_model': None,
                'alternative_models': []
            }

# Global instance
smart_selector = SmartModelSelector()
