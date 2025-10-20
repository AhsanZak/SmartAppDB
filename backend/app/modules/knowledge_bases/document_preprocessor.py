"""
Advanced Document Preprocessing
Superior text cleaning and normalization
"""
import re
from typing import Optional
from app.core.logger import logger


class DocumentPreprocessor:
    """
    Advanced document preprocessing for better RAG performance.
    """
    
    @staticmethod
    def clean_text(text: str, language: str = "ar") -> str:
        """
        Clean and normalize text for better processing.
        
        Args:
            text: Raw text
            language: Document language
            
        Returns:
            Cleaned text
        """
        if not text:
            return ""
        
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Remove page numbers (common patterns)
        text = re.sub(r'\bPage\s+\d+\b', '', text, flags=re.IGNORECASE)
        text = re.sub(r'\bصفحة\s+\d+\b', '', text)
        
        # Remove headers/footers (common patterns)
        text = re.sub(r'^[-=]{3,}$', '', text, flags=re.MULTILINE)
        
        # Normalize Arabic text if applicable
        if language == "ar":
            text = DocumentPreprocessor._normalize_arabic(text)
        
        # Remove URLs
        text = re.sub(r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+', '', text)
        
        # Remove email addresses
        text = re.sub(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', '', text)
        
        # Clean up excessive punctuation
        text = re.sub(r'([.!?،؛]){2,}', r'\1', text)
        
        # Remove very short lines (likely artifacts)
        lines = text.split('\n')
        lines = [line for line in lines if len(line.strip()) > 3]
        text = '\n'.join(lines)
        
        # Final cleanup
        text = text.strip()
        
        logger.debug(f"Cleaned text from {len(text)} to optimized length")
        return text
    
    @staticmethod
    def _normalize_arabic(text: str) -> str:
        """
        Normalize Arabic text for better matching.
        """
        # Normalize Arabic letters
        text = re.sub('[إأآا]', 'ا', text)
        text = re.sub('ى', 'ي', text)
        text = re.sub('ؤ', 'ء', text)
        text = re.sub('ئ', 'ء', text)
        text = re.sub('ة', 'ه', text)
        
        # Remove diacritics (تشكيل)
        text = re.sub(r'[\u064B-\u065F]', '', text)
        
        # Remove tatweel (ـ)
        text = re.sub('ـ', '', text)
        
        return text
    
    @staticmethod
    def extract_metadata(text: str) -> dict:
        """
        Extract metadata from document text.
        
        Returns:
            Dictionary with metadata
        """
        metadata = {
            "word_count": len(text.split()),
            "char_count": len(text),
            "has_arabic": bool(re.search(r'[\u0600-\u06FF]', text)),
            "has_english": bool(re.search(r'[a-zA-Z]', text)),
            "has_numbers": bool(re.search(r'\d', text)),
        }
        
        # Detect language
        arabic_ratio = len(re.findall(r'[\u0600-\u06FF]', text)) / max(len(text), 1)
        if arabic_ratio > 0.3:
            metadata["primary_language"] = "ar"
        else:
            metadata["primary_language"] = "en"
        
        return metadata
    
    @staticmethod
    def smart_chunking_boundaries(text: str) -> list:
        """
        Find intelligent chunk boundaries (paragraphs, sections).
        Better than fixed-size chunking.
        """
        boundaries = []
        
        # Find paragraph breaks (double newlines)
        for match in re.finditer(r'\n\s*\n', text):
            boundaries.append(match.start())
        
        # Find section headers (lines starting with numbers or bullets)
        for match in re.finditer(r'\n(\d+\.|•|○|▪)', text):
            boundaries.append(match.start())
        
        # Sort and deduplicate
        boundaries = sorted(set(boundaries))
        
        logger.debug(f"Found {len(boundaries)} intelligent chunk boundaries")
        return boundaries


# Global instance
doc_preprocessor = DocumentPreprocessor()

