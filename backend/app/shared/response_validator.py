"""
Response Validation System
نظام التحقق من صحة الاستجابات
"""

import re
import logging
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from .intelligent_extractor import intelligent_extractor

logger = logging.getLogger(__name__)

@dataclass
class ValidationResult:
    """Result of response validation"""
    is_valid: bool
    confidence: float
    issues: List[str]
    suggestions: List[str]

class ResponseValidator:
    """
    Intelligent response validation system
    نظام التحقق الذكي من الاستجابات
    """
    
    def __init__(self):
        self.no_info_phrases = [
            "لا يوجد معلومات كافية",
            "لا أستطيع العثور على معلومات",
            "لا يوجد معلومات في القاعدة المعرفية",
            "عذراً، لا يوجد معلومات",
            "لا أستطيع الإجابة على هذا السؤال",
            "لا يوجد معلومات ذات صلة",
            "لا أستطيع إنتاج إجابة مفيدة"
        ]
        
        self.low_confidence_phrases = [
            "قد تكون المعلومات محدودة",
            "قد لا تكون الإجابة دقيقة",
            "المعلومات المتاحة محدودة",
            "قد تكون المعلومات غير كاملة"
        ]
    
    def validate_response(
        self, 
        query: str, 
        response: str, 
        context_chunks: List[Dict], 
        language: str = "ar"
    ) -> ValidationResult:
        """
        Validate response quality and consistency
        التحقق من جودة واتساق الاستجابة
        """
        issues = []
        suggestions = []
        confidence = 1.0
        
        # Check 1: Response length validation
        if len(response.strip()) < 20:
            issues.append("الاستجابة قصيرة جداً")
            confidence -= 0.3
        
        # Check 2: No information contradiction
        if self._has_no_info_contradiction(response, context_chunks):
            issues.append("تناقض: يقول لا يوجد معلومات لكن يعرض مصادر")
            confidence -= 0.5
            suggestions.append("إزالة المصادر عند عدم وجود معلومات")
        
        # Check 3: Context relevance check
        if self._has_context_but_says_no_info(response, context_chunks):
            issues.append("يوجد سياق مناسب لكن يقول لا يوجد معلومات")
            confidence -= 0.4
            suggestions.append("التحقق من جودة السياق المقدم")
        
        # Check 4: Response quality assessment
        quality_score = self._assess_response_quality(response, query)
        if quality_score < 0.5:
            issues.append("جودة الاستجابة منخفضة")
            confidence -= 0.2
            suggestions.append("تحسين طريقة بناء الاستجابة")
        
        # Check 5: Source citation validation
        if self._has_invalid_source_citation(response, context_chunks):
            issues.append("استشهاد مصادر غير صحيح")
            confidence -= 0.3
            suggestions.append("التحقق من صحة المصادر المذكورة")
        
        # Check 6: Arabic text quality
        if language == "ar" and self._has_arabic_text_issues(response):
            issues.append("مشاكل في النص العربي")
            confidence -= 0.2
            suggestions.append("التحقق من جودة النص العربي")
        
        return ValidationResult(
            is_valid=confidence >= 0.6,
            confidence=confidence,
            issues=issues,
            suggestions=suggestions
        )
    
    def _has_no_info_contradiction(self, response: str, context_chunks: List[Dict]) -> bool:
        """Check if response says no info but provides sources"""
        has_no_info = any(phrase in response for phrase in self.no_info_phrases)
        has_sources = len(context_chunks) > 0
        
        return has_no_info and has_sources
    
    def _has_context_but_says_no_info(self, response: str, context_chunks: List[Dict]) -> bool:
        """Check if there's relevant context but response says no info"""
        if not context_chunks:
            return False
        
        # Check if context has substantial content
        total_context_length = sum(
            len(chunk.get("payload", {}).get("text", "")) 
            for chunk in context_chunks
        )
        
        has_substantial_context = total_context_length > 100
        says_no_info = any(phrase in response for phrase in self.no_info_phrases)
        
        return has_substantial_context and says_no_info
    
    def _assess_response_quality(self, response: str, query: str) -> float:
        """Assess the quality of the response"""
        score = 0.0
        
        # Length check
        if len(response) > 50:
            score += 0.2
        
        # Information density
        if len(response.split()) > 10:
            score += 0.2
        
        # Query relevance (simple keyword matching)
        query_words = set(query.lower().split())
        response_words = set(response.lower().split())
        common_words = query_words.intersection(response_words)
        
        if len(common_words) > 0:
            score += 0.3
        
        # Completeness indicators
        completeness_indicators = [
            "المادة", "البند", "الفقرة", "النص", "التعريف",
            "المادة رقم", "وفقاً للمادة", "طبقاً للمادة"
        ]
        
        if any(indicator in response for indicator in completeness_indicators):
            score += 0.3
        
        return min(score, 1.0)
    
    def _has_invalid_source_citation(self, response: str, context_chunks: List[Dict]) -> bool:
        """Check for invalid source citations"""
        # Check if response mentions sources but no actual sources provided
        source_indicators = ["المصدر:", "📚 المصدر:", "Source:", "📚 Source:"]
        has_source_mention = any(indicator in response for indicator in source_indicators)
        has_actual_sources = len(context_chunks) > 0
        
        return has_source_mention and not has_actual_sources
    
    def _has_arabic_text_issues(self, response: str) -> bool:
        """Check for Arabic text quality issues"""
        # Check for reversed text patterns
        reversed_patterns = [
            r'[a-zA-Z0-9][\u0600-\u06FF]+[a-zA-Z0-9]',  # Mixed direction
            r'^[^\u0600-\u06FF][\u0600-\u06FF]+$',  # Starts with non-Arabic
        ]
        
        for pattern in reversed_patterns:
            if re.search(pattern, response):
                return True
        
        return False
    
    def generate_corrected_response(
        self, 
        original_response: str, 
        context_chunks: List[Dict], 
        validation_result: ValidationResult,
        query: str = ""
    ) -> str:
        """
        Generate a corrected response based on validation results
        إنشاء استجابة مصححة بناءً على نتائج التحقق
        """
        if validation_result.is_valid:
            return original_response
        
        # Use intelligent extractor to get relevant information
        if context_chunks and query:
            extracted_info = intelligent_extractor.extract_information(query, context_chunks)
            
            if extracted_info and extracted_info.confidence >= 0.7:
                return f"{extracted_info.content}\n\n📚 المصدر: {self._format_sources(extracted_info.source_chunks)}"
        
        # If there's substantial context but response says no info
        if self._has_context_but_says_no_info(original_response, context_chunks):
            # Extract relevant information from context
            relevant_info = self._extract_relevant_info(context_chunks)
            if relevant_info:
                return f"بناءً على المعلومات المتاحة في القاعدة المعرفية:\n\n{relevant_info}\n\n📚 المصدر: {self._format_sources(context_chunks)}"
        
        # If response is too short but has context
        if len(original_response.strip()) < 20 and context_chunks:
            relevant_info = self._extract_relevant_info(context_chunks)
            if relevant_info:
                return f"المعلومات المتاحة:\n\n{relevant_info}\n\n📚 المصدر: {self._format_sources(context_chunks)}"
        
        # Default: provide a helpful message
        return "عذراً، لا أستطيع العثور على معلومات كافية في القاعدة المعرفية للإجابة على هذا السؤال. تأكد من أن السؤال متعلق بمحتوى المستندات الموجودة."
    
    def _extract_relevant_info(self, context_chunks: List[Dict]) -> str:
        """Extract relevant information from context chunks"""
        relevant_parts = []
        
        for chunk in context_chunks[:3]:  # Top 3 chunks
            text = chunk.get("payload", {}).get("text", "")
            score = chunk.get("score", 0)
            
            if text and score > 0.3:  # Only high-relevance chunks
                # Clean and truncate text
                clean_text = text.strip()[:500]  # Limit length
                relevant_parts.append(f"• {clean_text}")
        
        return "\n\n".join(relevant_parts) if relevant_parts else ""
    
    def _format_sources(self, context_chunks: List[Dict]) -> str:
        """Format sources for display"""
        sources = []
        for i, chunk in enumerate(context_chunks[:3], 1):
            doc_id = chunk.get("payload", {}).get("document_id", f"المصدر {i}")
            sources.append(f"[{i}]")
        
        return " ".join(sources)

# Global instance
response_validator = ResponseValidator()
