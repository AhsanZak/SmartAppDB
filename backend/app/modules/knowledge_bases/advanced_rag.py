"""
Advanced RAG Techniques
Superior to standard RAG implementations
"""
from typing import List, Dict, Any, Optional
from app.shared.ollama_client import ollama_client
from app.core.logger import logger


class AdvancedRAG:
    """
    Advanced RAG techniques for superior retrieval and generation.
    Implements state-of-the-art methods beyond basic RAG.
    """
    
    @staticmethod
    async def query_rewriting(
        original_query: str,
        language: str = "ar"
    ) -> List[str]:
        """
        Generate multiple variations of the query for better retrieval.
        Technique: Multi-Query Retrieval
        """
        system_msg = "أنت خبير في إعادة صياغة الأسئلة." if language == "ar" else "You are an expert at query rewriting."
        
        prompt = f"""قم بإنشاء 3 صيغ مختلفة لهذا السؤال تحافظ على المعنى:

السؤال الأصلي: {original_query}

الصيغ البديلة (كل صيغة في سطر منفصل):""" if language == "ar" else f"""Generate 3 different versions of this question that preserve the meaning:

Original question: {original_query}

Alternative versions (one per line):"""
        
        try:
            messages = [
                {"role": "system", "content": system_msg},
                {"role": "user", "content": prompt}
            ]
            
            response = await ollama_client.generate_chat_response(
                messages=messages,
                temperature=0.7,
            )
            
            # Parse variations
            variations = [original_query]  # Include original
            for line in response.split('\n'):
                line = line.strip()
                if line and not line.startswith('-') and not line.startswith('*'):
                    variations.append(line)
            
            logger.info(f"Generated {len(variations)} query variations")
            return variations[:4]  # Return max 4 variations
            
        except Exception as e:
            logger.error(f"Query rewriting failed: {e}")
            return [original_query]
    
    @staticmethod
    async def hypothetical_document_embedding(
        query: str,
        language: str = "ar"
    ) -> str:
        """
        HyDE: Generate a hypothetical document that would answer the query.
        This improves retrieval by matching document-to-document instead of query-to-document.
        """
        system_msg = "أنت خبير في كتابة مقاطع نصية دقيقة." if language == "ar" else "You are an expert at writing accurate text passages."
        
        prompt = f"""اكتب فقرة قصيرة (3-4 جمل) تجيب على هذا السؤال بشكل مباشر:

السؤال: {query}

الفقرة:""" if language == "ar" else f"""Write a short paragraph (3-4 sentences) that directly answers this question:

Question: {query}

Paragraph:"""
        
        try:
            messages = [
                {"role": "system", "content": system_msg},
                {"role": "user", "content": prompt}
            ]
            
            response = await ollama_client.generate_chat_response(
                messages=messages,
                temperature=0.3,
            )
            
            logger.info("Generated hypothetical document")
            return response.strip()
            
        except Exception as e:
            logger.error(f"HyDE generation failed: {e}")
            return query
    
    @staticmethod
    def rerank_results(
        query: str,
        results: List[Dict[str, Any]],
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Rerank results using advanced scoring.
        Combines semantic similarity with additional heuristics.
        """
        scored_results = []
        
        for result in results:
            text = result.get("payload", {}).get("text", "")
            base_score = result.get("score", 0.0)
            
            # Additional scoring factors
            length_score = min(len(text) / 1000, 1.0)  # Prefer moderate length
            position_score = 1.0 - (result.get("payload", {}).get("chunk_index", 0) * 0.05)  # Slight preference for earlier chunks
            
            # Combined score
            final_score = (base_score * 0.7) + (length_score * 0.2) + (position_score * 0.1)
            
            scored_results.append({
                **result,
                "final_score": final_score,
                "base_score": base_score
            })
        
        # Sort by final score
        scored_results.sort(key=lambda x: x["final_score"], reverse=True)
        
        logger.info(f"Reranked {len(results)} results")
        return scored_results[:top_k]
    
    @staticmethod
    def diversify_results(
        results: List[Dict[str, Any]],
        diversity_threshold: float = 0.8
    ) -> List[Dict[str, Any]]:
        """
        Ensure diversity in retrieved results to avoid redundancy.
        Uses MMR (Maximal Marginal Relevance) concept.
        """
        if not results:
            return results
        
        diversified = [results[0]]  # Always include top result
        
        for result in results[1:]:
            text = result.get("payload", {}).get("text", "")
            
            # Check similarity with already selected results
            is_diverse = True
            for selected in diversified:
                selected_text = selected.get("payload", {}).get("text", "")
                
                # Simple diversity check (can be improved with actual embeddings)
                common_words = set(text.lower().split()) & set(selected_text.lower().split())
                similarity = len(common_words) / max(len(text.split()), len(selected_text.split()))
                
                if similarity > diversity_threshold:
                    is_diverse = False
                    break
            
            if is_diverse:
                diversified.append(result)
        
        logger.info(f"Diversified results from {len(results)} to {len(diversified)}")
        return diversified
    
    @staticmethod
    async def context_compression(
        query: str,
        contexts: List[str],
        language: str = "ar"
    ) -> str:
        """
        Compress and extract only the most relevant parts from retrieved contexts.
        Reduces noise and improves answer quality.
        """
        if not contexts:
            return ""
        
        # If contexts are short enough, return as is
        total_length = sum(len(c) for c in contexts)
        if total_length < 2000:
            return "\n\n".join(contexts)
        
        system_msg = "أنت خبير في استخلاص المعلومات الأساسية." if language == "ar" else "You are an expert at extracting essential information."
        
        prompt = f"""من النصوص التالية، استخرج فقط المعلومات المتعلقة مباشرة بالسؤال:

السؤال: {query}

النصوص:
{chr(10).join(f'[{i+1}] {ctx}' for i, ctx in enumerate(contexts))}

المعلومات المستخرجة:""" if language == "ar" else f"""From the following texts, extract only the information directly related to the question:

Question: {query}

Texts:
{chr(10).join(f'[{i+1}] {ctx}' for i, ctx in enumerate(contexts))}

Extracted information:"""
        
        try:
            messages = [
                {"role": "system", "content": system_msg},
                {"role": "user", "content": prompt}
            ]
            
            response = await ollama_client.generate_chat_response(
                messages=messages,
                temperature=0.1,
                max_tokens=1000,
            )
            
            logger.info("Compressed context successfully")
            return response.strip()
            
        except Exception as e:
            logger.error(f"Context compression failed: {e}")
            # Fallback to truncation
            return "\n\n".join(contexts)[:2000]


# Global instance
advanced_rag = AdvancedRAG()

