"""
Intelligent Information Extractor
مستخرج المعلومات الذكي
"""

import re
import logging
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass

logger = logging.getLogger(__name__)

@dataclass
class ExtractedInfo:
    """Extracted information from context"""
    content: str
    confidence: float
    source_chunks: List[Dict]
    metadata: Dict[str, any]

class IntelligentExtractor:
    """
    Intelligent information extraction system
    نظام استخراج المعلومات الذكي
    """
    
    def __init__(self):
        self.article_patterns = [
            r'المادة\s+(\d+)',
            r'البند\s+(\d+)',
            r'الفقرة\s+(\d+)',
            r'المادة\s+رقم\s+(\d+)',
            r'وفقاً\s+للمادة\s+(\d+)',
            r'طبقاً\s+للمادة\s+(\d+)'
        ]
        
        self.definition_patterns = [
            r'تعريف[:\s]+(.+?)(?:\n|$)',
            r'يقصد\s+ب(.+?)(?:\n|$)',
            r'المقصود\s+ب(.+?)(?:\n|$)',
            r'هو\s+(.+?)(?:\n|$)',
            r'تعني\s+(.+?)(?:\n|$)'
        ]
    
    def extract_information(
        self, 
        query: str, 
        context_chunks: List[Dict]
    ) -> Optional[ExtractedInfo]:
        """
        Extract relevant information from context chunks
        استخراج المعلومات ذات الصلة من قطع السياق
        """
        if not context_chunks:
            return None
        
        # Analyze query type
        query_type = self._analyze_query_type(query)
        logger.info(f"Query type: {query_type}")
        
        # Extract based on query type
        if query_type == "article_lookup":
            return self._extract_article_info(query, context_chunks)
        elif query_type == "definition":
            return self._extract_definition(query, context_chunks)
        elif query_type == "procedure":
            return self._extract_procedure_info(query, context_chunks)
        else:
            return self._extract_general_info(query, context_chunks)
    
    def _analyze_query_type(self, query: str) -> str:
        """Analyze the type of query"""
        query_lower = query.lower()
        
        # Article lookup patterns
        article_indicators = [
            "المادة", "البند", "الفقرة", "رقم", "مادة رقم"
        ]
        
        if any(indicator in query_lower for indicator in article_indicators):
            return "article_lookup"
        
        # Definition patterns
        definition_indicators = [
            "ما هو", "ما هي", "تعريف", "يقصد", "المقصود"
        ]
        
        if any(indicator in query_lower for indicator in definition_indicators):
            return "definition"
        
        # Procedure patterns
        procedure_indicators = [
            "الإجراءات", "الخطوات", "كيف", "ما هي الخطوات"
        ]
        
        if any(indicator in query_lower for indicator in procedure_indicators):
            return "procedure"
        
        return "general"
    
    def _extract_article_info(self, query: str, context_chunks: List[Dict]) -> Optional[ExtractedInfo]:
        """Extract specific article information"""
        # Find article number in query
        article_number = self._find_article_number(query)
        if not article_number:
            return None
        
        # Search for article content
        relevant_chunks = []
        article_content = []
        
        for chunk in context_chunks:
            text = chunk.get("payload", {}).get("text", "")
            score = chunk.get("score", 0)
            
            # Check if chunk contains the article
            if self._chunk_contains_article(text, article_number):
                relevant_chunks.append(chunk)
                
                # Extract article content
                article_text = self._extract_article_content(text, article_number)
                if article_text:
                    article_content.append(article_text)
        
        if article_content:
            return ExtractedInfo(
                content=f"المادة {article_number}:\n\n" + "\n\n".join(article_content),
                confidence=0.9,
                source_chunks=relevant_chunks,
                metadata={"article_number": article_number, "query_type": "article_lookup"}
            )
        
        return None
    
    def _find_article_number(self, query: str) -> Optional[str]:
        """Find article number in query"""
        for pattern in self.article_patterns:
            match = re.search(pattern, query, re.IGNORECASE)
            if match:
                return match.group(1)
        return None
    
    def _chunk_contains_article(self, text: str, article_number: str) -> bool:
        """Check if chunk contains specific article"""
        patterns = [
            f"المادة\\s+{article_number}\\b",
            f"البند\\s+{article_number}\\b",
            f"الفقرة\\s+{article_number}\\b",
            f"المادة\\s+رقم\\s+{article_number}\\b"
        ]
        
        for pattern in patterns:
            if re.search(pattern, text, re.IGNORECASE):
                return True
        
        return False
    
    def _extract_article_content(self, text: str, article_number: str) -> str:
        """Extract article content from text"""
        # Find article start
        start_patterns = [
            f"المادة\\s+{article_number}\\s*[:-]?\\s*",
            f"البند\\s+{article_number}\\s*[:-]?\\s*",
            f"الفقرة\\s+{article_number}\\s*[:-]?\\s*"
        ]
        
        start_pos = -1
        for pattern in start_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                start_pos = match.end()
                break
        
        if start_pos == -1:
            return ""
        
        # Extract content until next article or end
        remaining_text = text[start_pos:]
        
        # Find next article
        next_article_pattern = r"(المادة|البند|الفقرة)\s+\d+"
        next_match = re.search(next_article_pattern, remaining_text)
        
        if next_match:
            content = remaining_text[:next_match.start()]
        else:
            content = remaining_text
        
        # Clean content
        content = content.strip()
        if len(content) > 1000:  # Limit length
            content = content[:1000] + "..."
        
        return content
    
    def _extract_definition(self, query: str, context_chunks: List[Dict]) -> Optional[ExtractedInfo]:
        """Extract definition information"""
        # Find definition term
        definition_term = self._find_definition_term(query)
        if not definition_term:
            return None
        
        # Search for definition in chunks
        relevant_chunks = []
        definitions = []
        
        for chunk in context_chunks:
            text = chunk.get("payload", {}).get("text", "")
            score = chunk.get("score", 0)
            
            # Check if chunk contains definition
            definition_text = self._extract_definition_from_text(text, definition_term)
            if definition_text:
                relevant_chunks.append(chunk)
                definitions.append(definition_text)
        
        if definitions:
            return ExtractedInfo(
                content=f"تعريف {definition_term}:\n\n" + "\n\n".join(definitions),
                confidence=0.8,
                source_chunks=relevant_chunks,
                metadata={"definition_term": definition_term, "query_type": "definition"}
            )
        
        return None
    
    def _find_definition_term(self, query: str) -> Optional[str]:
        """Find definition term in query"""
        # Extract term after "ما هو" or "ما هي"
        patterns = [
            r"ما هو\s+(.+?)(?:\?|$)",
            r"ما هي\s+(.+?)(?:\?|$)",
            r"تعريف\s+(.+?)(?:\?|$)"
        ]
        
        for pattern in patterns:
            match = re.search(pattern, query, re.IGNORECASE)
            if match:
                return match.group(1).strip()
        
        return None
    
    def _extract_definition_from_text(self, text: str, term: str) -> str:
        """Extract definition from text"""
        # Look for definition patterns
        for pattern in self.definition_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE | re.MULTILINE)
            for match in matches:
                definition = match.group(1).strip()
                if len(definition) > 20 and len(definition) < 500:
                    return definition
        
        return ""
    
    def _extract_procedure_info(self, query: str, context_chunks: List[Dict]) -> Optional[ExtractedInfo]:
        """Extract procedure information"""
        relevant_chunks = []
        procedure_steps = []
        
        for chunk in context_chunks:
            text = chunk.get("payload", {}).get("text", "")
            score = chunk.get("score", 0)
            
            # Look for procedure steps
            steps = self._extract_procedure_steps(text)
            if steps:
                relevant_chunks.append(chunk)
                procedure_steps.extend(steps)
        
        if procedure_steps:
            return ExtractedInfo(
                content="الإجراءات المطلوبة:\n\n" + "\n\n".join(procedure_steps),
                confidence=0.8,
                source_chunks=relevant_chunks,
                metadata={"query_type": "procedure"}
            )
        
        return None
    
    def _extract_procedure_steps(self, text: str) -> List[str]:
        """Extract procedure steps from text"""
        steps = []
        
        # Look for numbered steps
        step_pattern = r"(\d+)[\.\)]\s*(.+?)(?=\n\d+[\.\)]|\n\n|$)"
        matches = re.finditer(step_pattern, text, re.MULTILINE)
        
        for match in matches:
            step_text = match.group(2).strip()
            if len(step_text) > 10 and len(step_text) < 300:
                steps.append(f"{match.group(1)}. {step_text}")
        
        return steps
    
    def _extract_general_info(self, query: str, context_chunks: List[Dict]) -> Optional[ExtractedInfo]:
        """Extract general information"""
        if not context_chunks:
            return None
        
        # Get top relevant chunks
        top_chunks = sorted(context_chunks, key=lambda x: x.get("score", 0), reverse=True)[:3]
        
        # Extract relevant information
        relevant_info = []
        for chunk in top_chunks:
            text = chunk.get("payload", {}).get("text", "")
            score = chunk.get("score", 0)
            
            if score > 0.3:  # Only high-relevance chunks
                # Clean and truncate text
                clean_text = text.strip()[:400]  # Limit length
                if clean_text:
                    relevant_info.append(clean_text)
        
        if relevant_info:
            return ExtractedInfo(
                content="المعلومات المتاحة:\n\n" + "\n\n".join(relevant_info),
                confidence=0.7,
                source_chunks=top_chunks,
                metadata={"query_type": "general"}
            )
        
        return None

# Global instance
intelligent_extractor = IntelligentExtractor()
