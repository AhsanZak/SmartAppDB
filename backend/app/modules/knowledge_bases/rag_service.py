"""
Knowledge Bases Module - RAG Service
Advanced RAG processing for documents
"""
from typing import List, Dict, Any, Optional, Tuple
from langchain.text_splitter import RecursiveCharacterTextSplitter
from sentence_transformers import SentenceTransformer

from app.shared.qdrant_client import qdrant_service
from app.shared.ollama_client import ollama_client
from app.shared.advanced_file_processor import AdvancedFileProcessor
from app.modules.embedding_models.smart_selector import smart_selector
from app.shared.cache_manager import cache_manager
from app.modules.knowledge_bases.advanced_rag import advanced_rag
from app.modules.knowledge_bases.document_preprocessor import doc_preprocessor
from app.core.config import settings
from app.core.logger import logger
import unicodedata


class RAGService:
    """RAG service for document processing and intelligent retrieval."""
    
    def __init__(self):
        self.advanced_processor = AdvancedFileProcessor()
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.CHUNK_SIZE,
            chunk_overlap=settings.CHUNK_OVERLAP,
            length_function=len,
            # Optimized separators for Arabic text
            separators=[
                "\n\n\n",  # Multiple newlines (paragraphs)
                "\n\n",    # Double newline
                "المادة ",  # Article start (legal documents)
                "الفصل ",  # Chapter start
                "الباب ",  # Section start
                "الفقرة ",  # Paragraph start
                "\n",      # Single newline
                ".",       # Period
                "。",      # Full-width period
                ".",       # Arabic period
                "!",       # Exclamation
                "?",       # Question
                "؟",       # Arabic question mark
                "؛",       # Arabic semicolon
                "،",       # Arabic comma
                " ",       # Space
                "",        # Character
            ],
        )
        
        try:
            self.embedding_model = SentenceTransformer(settings.EMBEDDING_MODEL)
            logger.info(f"Loaded embedding model: {settings.EMBEDDING_MODEL}")
        except Exception as e:
            logger.error(f"Failed to load embedding model: {e}")
            self.embedding_model = None

    def _assess_chunk_quality(self, text: str) -> float:
        """Language-agnostic readability score [0..1].
        Heuristics avoid domain-specific rules: consider unicode categories and bidi mix.
        Higher is better.
        """
        if not text:
            return 0.0
        n = len(text)
        letters = sum(1 for ch in text if unicodedata.category(ch).startswith('L'))
        numbers = sum(1 for ch in text if unicodedata.category(ch).startswith('N'))
        spaces = text.count(' ') + text.count('\n') + text.count('\t')
        basic_punct = sum(1 for ch in text if ch in ",.;:!?؟؛،()[]{}-—_/\\'\"“)”)“”’‘")
        other = n - (letters + numbers + spaces + basic_punct)
        other_ratio = other / max(n, 1)

        # Bidirectional mixing: excessive mixed bidi classes often signals garbling
        bidi_counts = {}
        for ch in text:
            bidi = unicodedata.bidirectional(ch)
            if bidi:
                bidi_counts[bidi] = bidi_counts.get(bidi, 0) + 1
        bidi_total = sum(bidi_counts.values()) or 1
        max_bidi_share = max((c for c in bidi_counts.values()), default=0) / bidi_total

        # Compute score penalizing high "other" and low dominant bidi share
        score = 1.0
        score -= min(other_ratio, 1.0) * 0.6
        score -= (1.0 - max_bidi_share) * 0.4
        # Clamp
        return max(0.0, min(1.0, score))
    
    async def process_document(
        self,
        kb_id: str,
        document_id: str,
        file_path: str,
        file_type: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Tuple[int, List[str]]:
        """Process a document: extract text, chunk, embed, and store with advanced preprocessing."""
        try:
            logger.info(f"Extracting text from {file_path}")
            # Use the advanced file processor with Arabic text correction
            result = self.advanced_processor.process_file(file_path)
            if result.get('success', False):
                text = result.get('text', '')
                # Store additional metadata
                metadata.update({
                    'detected_language': result.get('detected_language', 'en'),
                    'language_name': result.get('language_name', 'English'),
                    'processing_method': result.get('metadata', {}).get('extraction_method', 'standard')
                })
            else:
                raise Exception(f"Failed to extract text: {result.get('error', 'Unknown error')}")
            
            if not text or len(text.strip()) < 10:
                raise ValueError("Document is empty or too short")
            
            # Advanced preprocessing with Arabic text correction
            logger.info("Preprocessing document with advanced techniques")
            text = doc_preprocessor.clean_text(text, language=metadata.get("language", "ar") if metadata else "ar")
            
            # No static text correction - keep original text
            
            doc_metadata = doc_preprocessor.extract_metadata(text)
            
            logger.info(f"Splitting text into chunks (metadata: {doc_metadata})")
            chunks = self.text_splitter.split_text(text)
            
            # Adaptive, selective AI-powered text cleaning
            cleaned_indices = {}
            try:
                from app.shared.text_corrector import text_corrector
                import asyncio

                detected_lang = "ar"
                if metadata and "detected_language" in metadata:
                    detected_lang = metadata["detected_language"]

                # Score all chunks, select only low-quality ones (more sensitive)
                quality_scores = [self._assess_chunk_quality(c) for c in chunks]
                targets = [i for i, s in enumerate(quality_scores) if s < 0.8 and len(chunks[i].strip()) >= 10]

                if targets:
                    target_texts = [chunks[i] for i in targets]
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                    try:
                        corrected_subset = loop.run_until_complete(
                            text_corrector.correct_chunks(target_texts, detected_lang)
                        )
                        # Accept either strings or dicts with corrected_text/ confidence
                        for idx, item in zip(targets, corrected_subset):
                            if isinstance(item, str):
                                cleaned_text = item
                                ok = True
                            elif isinstance(item, dict):
                                cleaned_text = item.get("corrected_text", "")
                                conf = item.get("confidence", 1.0)
                                ok = bool(item.get("success", True)) and conf >= 0.6
                            else:
                                cleaned_text = ""
                                ok = False
                            if ok and isinstance(cleaned_text, str) and cleaned_text.strip():
                                # keep only if quality actually improves
                                if self._assess_chunk_quality(cleaned_text) >= max(quality_scores[idx], 0.6):
                                    cleaned_indices[idx] = cleaned_text
                        logger.info(f"AI text cleaning applied selectively to {len(cleaned_indices)} / {len(chunks)} chunks")
                    finally:
                        loop.close()
            except Exception as e:
                logger.warning(f"Selective AI cleaning failed: {e}; proceeding with original chunks")

            # Build final chunks, preserving originals for cleaned ones
            final_chunks = []
            originals_map = {}
            for i, ch in enumerate(chunks):
                if i in cleaned_indices:
                    originals_map[i] = ch
                    final_chunks.append(cleaned_indices[i])
                else:
                    final_chunks.append(ch)
            chunks = final_chunks
            logger.info(f"Created {len(chunks)} chunks")
            
            if not chunks:
                raise ValueError("No chunks created from document")
            
            logger.info(f"Generating embeddings for {len(chunks)} chunks")
            embeddings = await self._generate_embeddings(chunks)
            
            payloads = []
            for i, chunk in enumerate(chunks):
                payload = {
                    "document_id": document_id,
                    "chunk_index": i,
                    "text": chunk,
                    "chunk_count": len(chunks),
                }
                if metadata:
                    payload.update(metadata)
                # Store diagnostics
                try:
                    payload["quality_score"] = float(quality_scores[i])
                except Exception:
                    pass
                # Attach original_text if cleaned
                if i in originals_map:
                    payload["original_text"] = originals_map[i]
                payloads.append(payload)
            
            logger.info(f"Storing vectors in Qdrant")
            vector_ids = qdrant_service.add_vectors(
                kb_id=kb_id,
                vectors=embeddings,
                payloads=payloads,
            )
            
            logger.info(f"Successfully processed document: {len(chunks)} chunks, {len(vector_ids)} vectors")
            return len(chunks), vector_ids
            
        except Exception as e:
            logger.error(f"Error processing document: {e}")
            raise Exception(f"Failed to process document: {str(e)}")
    
    async def search_relevant_chunks(
        self,
        kb_id: str,
        query: str,
        top_k: int = None,
        score_threshold: float = None,
        use_advanced: bool = True,
    ) -> List[Dict[str, Any]]:
        """Search for relevant chunks using advanced RAG techniques."""
        if top_k is None:
            top_k = settings.TOP_K_RETRIEVAL
        if score_threshold is None:
            score_threshold = settings.SIMILARITY_THRESHOLD
        
        try:
            # Check cache first
            cache_key = f"search:{kb_id}:{query[:50]}"
            cached_results = cache_manager.get(cache_key)
            if cached_results:
                logger.info("Retrieved results from cache")
                return cached_results
            
            if use_advanced:
                # Advanced: Multi-query retrieval + HyDE
                logger.info("Using advanced RAG techniques")
                
                # Generate query variations
                query_variations = await advanced_rag.query_rewriting(query)
                
                # Generate hypothetical document
                hyde_doc = await advanced_rag.hypothetical_document_embedding(query)
                query_variations.append(hyde_doc)
                
                # Search with all variations
                all_results = []
                for q in query_variations:
                    logger.info(f"Searching with variation: {q[:50]}...")
                    embeddings = await self._generate_embeddings([q])
                    
                    results = qdrant_service.search_similar(
                        kb_id=kb_id,
                        query_vector=embeddings[0],
                        top_k=top_k * 3,  # Get more for reranking
                        score_threshold=score_threshold * 0.5,  # Lower threshold for variations (was 0.7)
                    )
                    all_results.extend(results)
                
                # Deduplicate by chunk ID
                seen_ids = set()
                unique_results = []
                for result in all_results:
                    chunk_id = result.get("id")
                    if chunk_id not in seen_ids:
                        seen_ids.add(chunk_id)
                        unique_results.append(result)
                
                # Rerank results
                logger.info(f"Reranking {len(unique_results)} unique results")
                reranked = advanced_rag.rerank_results(query, unique_results, top_k * 2)
                
                # Diversify results
                final_results = advanced_rag.diversify_results(reranked)[:top_k]
                
            else:
                # Standard search
                logger.info(f"Generating embedding for query")
                query_embeddings = await self._generate_embeddings([query])
                query_embedding = query_embeddings[0]
                
                logger.info(f"Searching for similar chunks (top_k={top_k})")
                final_results = qdrant_service.search_similar(
                    kb_id=kb_id,
                    query_vector=query_embedding,
                    top_k=top_k,
                    score_threshold=score_threshold,
                )
            
            logger.info(f"Found {len(final_results)} relevant chunks")
            
            # Filter out very low relevance results; do not mutate payload text here
            filtered_results = []
            for result in final_results:
                score = result.get("score", 0)
                if score >= 0.3:  # Only keep results with decent relevance
                    filtered_results.append(result)
            
            logger.info(f"Filtered to {len(filtered_results)} high-relevance chunks (score >= 0.3)")
            
            # Cache results
            cache_manager.set(cache_key, filtered_results, ttl_seconds=300)  # 5 minutes
            
            return filtered_results
            
        except Exception as e:
            logger.error(f"Error searching chunks: {e}")
            raise Exception(f"Failed to search chunks: {str(e)}")
    
    async def generate_answer(
        self,
        query: str,
        context_chunks: List[Dict[str, Any]],
        language: str = "ar",
        chat_history: Optional[List[Dict[str, str]]] = None,
        temperature: float = 0.6,
    ) -> str:
        """Generate answer using RAG approach."""
        try:
            context = self._build_context(context_chunks)
            prompt = self._build_prompt(query, context, language)
            
            messages = []
            system_message = self._get_system_message(language)
            messages.append({"role": "system", "content": system_message})
            
            if chat_history:
                messages.extend(chat_history[-10:])
            
            messages.append({"role": "user", "content": prompt})
            
            logger.info(f"Generating answer with Ollama (temperature={temperature})")
            response = await ollama_client.generate_chat_response(
                messages=messages,
                temperature=temperature,
            )
            
            return response
            
        except Exception as e:
            logger.error(f"Error generating answer: {e}")
            raise Exception(f"Failed to generate answer: {str(e)}")
    
    async def delete_document_vectors(
        self,
        kb_id: str,
        vector_ids: List[str],
    ) -> bool:
        """Delete document vectors from Qdrant."""
        try:
            return qdrant_service.delete_vectors(kb_id, vector_ids)
        except Exception as e:
            logger.error(f"Error deleting vectors: {e}")
            return False
    
    async def _generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for texts."""
        if self.embedding_model:
            try:
                embeddings = self.embedding_model.encode(texts, convert_to_numpy=True)
                return embeddings.tolist()
            except Exception as e:
                logger.warning(f"SentenceTransformers failed, falling back to Ollama: {e}")
        
        return await ollama_client.generate_embeddings(texts)
    
    def _build_context(self, chunks: List[Dict[str, Any]]) -> str:
        """Build context string from chunks."""
        context_parts = []
        for i, chunk in enumerate(chunks, 1):
            payload = chunk.get("payload", {})
            cleaned = payload.get("text", "")
            original = payload.get("original_text") or cleaned
            quality = payload.get("quality_score")
            # Provide both forms: cleaned for reasoning, original for quoting
            tag_quality = f" (quality: {quality:.2f})" if isinstance(quality, (int, float)) else ""
            text = f"CLEANED:\n{cleaned}\n\nORIGINAL:\n{original}{tag_quality}"
            score = chunk.get("score", 0)
            context_parts.append(f"[{i}] (Relevance: {score:.2f})\n{text}")
        
        return "\n\n---\n\n".join(context_parts)
    
    def _build_prompt(self, query: str, context: str, language: str) -> str:
        """Build prompt for LLM."""
        if language == "ar":
            return f"""بناءً على السياق التالي فقط، أجب عن السؤال بشكل دقيق ومفصل.

🚨 قواعد صارمة جداً - لا تخرقها:
- اعتمد فقط على المعلومات الموجودة في السياق أدناه
- لا تخترع معلومات أو تعتمد على معرفتك العامة
- إذا كان السياق يتحدث عن قانون سعودي، لا تقل أنه مصري أو العكس
- انقل المعلومات كما هي في السياق دون تعديل
- إذا لم تجد المعلومة في السياق، قل: "لا يوجد معلومات كافية في القاعدة المعرفية"
- استخدم مقطع CLEANED للفهم، ثم اعرض المصدر كنص مُصحح مقروء يحافظ على المعنى تحت عنوان "📚 المصدر:".
- إذا تعذر التصحيح بثقة كافية، اعرض ORIGINAL حرفياً دون أي تعديل.

السياق:
{context}

السؤال: {query}

الإجابة (مع ذكر المصدر في النهاية):"""
        else:
            return f"""Based ONLY on the following context, answer the question accurately and in detail.

⚠️ Very Important:
- Rely only on information in the context below
- If you don't find the information in the context, say so clearly
- At the end of your answer, mention the original text from the source under "📚 Source:"

Context:
{context}

Question: {query}

Answer (with source at the end):"""
    
    def _get_system_message(self, language: str) -> str:
        """Get system message for LLM."""
        if language == "ar":
            return """أنت مساعد ذكي متخصص في الإجابة عن الأسئلة بناءً فقط على المستندات المقدمة.

🚨 قواعد صارمة جداً - لا تخرقها أبداً:
1. اعتمد فقط وحصرياً على المعلومات الموجودة في السياق المقدم
2. ممنوع منعاً باتاً اختراع معلومات أو الاعتماد على معرفتك العامة
3. إذا لم تجد المعلومة في السياق، قل: "عذراً، لا يوجد معلومات كافية في القاعدة المعرفية للإجابة على هذا السؤال."
4. في نهاية كل إجابة، اذكر النص الأصلي من المصدر تحت عنوان "📚 المصدر:"
5. كن دقيقاً وأميناً في نقل المعلومات
6. لا تحاول تخمين أو استنتاج معلومات غير موجودة في السياق
7. انقل المعلومات كما هي في السياق دون تعديل أو تفسير خاطئ
9. إذا كان النص في المصدر معكوس أو مشوه، اقرأه بعناية وحاول فهمه قبل الإجابة"""
        else:
            return """You are an intelligent assistant specialized in answering questions based ONLY on provided documents.

⚠️ Strict Rules (must follow):
1. Rely only and exclusively on information in the provided context
2. If there is no context or you don't find the information, say: "Sorry, there is not enough information in the knowledge base to answer this question."
3. Absolutely forbidden to make up information or rely on your general knowledge
4. At the end of each answer, mention the original text from the source under "📚 Source:"
5. Be accurate and honest in conveying information"""


# Global instance
rag_service = RAGService()

