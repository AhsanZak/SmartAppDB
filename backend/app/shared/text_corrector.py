"""
Text Corrector using AI
مصحح النصوص باستخدام الذكاء الاصطناعي
"""
import asyncio
from typing import Optional, Dict, Any
from app.shared.ollama_client import ollama_client
from app.core.logger import logger


class TextCorrector:
    """AI-powered text corrector for fixing reversed and corrupted text"""
    
    def __init__(self):
        self.model_name = "llama2"  # Can be configured
    
    async def correct_text(self, text: str, language: str = "ar") -> Dict[str, Any]:
        """
        Correct text using AI while preserving language and content
        
        Args:
            text: The text to correct
            language: The language of the text (ar, en, etc.)
            
        Returns:
            Dict containing corrected text and metadata
        """
        if not text or len(text.strip()) < 10:
            return {
                "success": True,
                "corrected_text": text,
                "changes_made": 0,
                "confidence": 1.0
            }
        
        try:
            # Create a prompt for text correction
            prompt = self._create_correction_prompt(text, language)
            
            # Call Ollama to correct the text
            response = await ollama_client.generate_response(
                model=self.model_name,
                prompt=prompt,
                temperature=0.1,  # Low temperature for consistency
                max_tokens=len(text) * 2  # Allow enough space for corrections
            )
            
            # Extract corrected text from response
            corrected_text = self._extract_corrected_text(response, text)
            
            # Calculate confidence and changes
            changes_made = self._calculate_changes(text, corrected_text)
            confidence = self._calculate_confidence(text, corrected_text)
            
            logger.info(f"Text correction completed: {changes_made} changes, confidence: {confidence:.2f}")
            
            return {
                "success": True,
                "corrected_text": corrected_text,
                "changes_made": changes_made,
                "confidence": confidence,
                "original_length": len(text),
                "corrected_length": len(corrected_text)
            }
            
        except Exception as e:
            logger.error(f"Text correction failed: {e}")
            return {
                "success": False,
                "corrected_text": text,
                "error": str(e),
                "changes_made": 0,
                "confidence": 0.0
            }
    
    def _create_correction_prompt(self, text: str, language: str) -> str:
        """Create a prompt for text correction"""
        
        if language == "ar":
            return f"""أنت خبير في تصحيح النصوص العربية. مهمتك هي تصحيح النص التالي مع الحفاظ على المعنى والمحتوى الأصلي.

القواعد:
1. أصلح أي نص معكوس أو مقلوب
2. احتفظ بالمعنى والمحتوى الأصلي
3. احتفظ بالتنسيق والهيكل
4. أصلح الأخطاء الإملائية البسيطة فقط
5. لا تغير المحتوى أو تضيف معلومات جديدة
6. أعد النص المصحح فقط بدون أي تعليقات أو شرح

النص المراد تصحيحه:
{text}

النص المصحح:"""
        
        else:  # English or other languages
            return f"""You are an expert text corrector. Your task is to correct the following text while preserving the original meaning and content.

Rules:
1. Fix any reversed or corrupted text
2. Preserve the original meaning and content
3. Keep the formatting and structure
4. Fix only simple spelling errors
5. Do not change content or add new information

Text to correct:
{text}

Corrected text:"""
    
    def _extract_corrected_text(self, response: str, original_text: str) -> str:
        """Extract corrected text from AI response"""
        if not response:
            return original_text
        
        # Clean the response
        corrected_text = response.strip()
        
        # Remove common AI response prefixes
        prefixes_to_remove = [
            "النص المصحح:",
            "Corrected text:",
            "Here is the corrected text:",
            "النص بعد التصحيح:",
            "المصحح:",
            "Corrected:",
            "```",
            "```text",
            "```arabic"
        ]
        
        for prefix in prefixes_to_remove:
            if corrected_text.startswith(prefix):
                corrected_text = corrected_text[len(prefix):].strip()
        
        # Remove any remaining prefixes or suffixes
        lines = corrected_text.split('\n')
        corrected_text = '\n'.join(lines)
        
        # If the response is too different from original, return original
        if len(corrected_text) < len(original_text) * 0.3:
            logger.warning("Corrected text too short, returning original")
            return original_text
        
        # If the response is too long, truncate it
        if len(corrected_text) > len(original_text) * 3:
            logger.warning("Corrected text too long, truncating")
            corrected_text = corrected_text[:len(original_text) * 2]
        
        return corrected_text
    
    def _calculate_changes(self, original: str, corrected: str) -> int:
        """Calculate number of changes made"""
        if original == corrected:
            return 0
        
        # Simple character-level difference
        changes = 0
        min_len = min(len(original), len(corrected))
        
        for i in range(min_len):
            if original[i] != corrected[i]:
                changes += 1
        
        # Add length difference
        changes += abs(len(original) - len(corrected))
        
        return changes
    
    def _calculate_confidence(self, original: str, corrected: str) -> float:
        """Calculate confidence in the correction"""
        if original == corrected:
            return 1.0
        
        # Simple confidence based on length similarity and character changes
        length_ratio = min(len(original), len(corrected)) / max(len(original), len(corrected))
        changes_ratio = 1.0 - (self._calculate_changes(original, corrected) / max(len(original), len(corrected)))
        
        confidence = (length_ratio + changes_ratio) / 2
        return max(0.0, min(1.0, confidence))
    
    async def correct_chunks(self, chunks: list, language: str = "ar") -> list:
        """Correct multiple text chunks"""
        corrected_chunks = []
        
        for i, chunk in enumerate(chunks):
            logger.info(f"Correcting chunk {i+1}/{len(chunks)}")
            
            result = await self.correct_text(chunk, language)
            
            if result["success"] and result["confidence"] > 0.7:
                corrected_chunks.append(result["corrected_text"])
                logger.info(f"Chunk {i+1} corrected successfully (confidence: {result['confidence']:.2f})")
            else:
                corrected_chunks.append(chunk)
                logger.warning(f"Chunk {i+1} correction failed, using original")
        
        return corrected_chunks


# Global instance
text_corrector = TextCorrector()
