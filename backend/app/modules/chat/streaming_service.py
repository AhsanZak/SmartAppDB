"""
Streaming Response Service
For real-time chat responses
"""
from typing import AsyncGenerator, List, Dict, Any
from app.shared.ollama_client import ollama_client
from app.shared.response_validator import response_validator
from app.core.logger import logger


class StreamingService:
    """
    Handles streaming responses for better UX.
    Critical for large responses.
    """
    
    @staticmethod
    async def stream_chat_response(
        query: str,
        context_chunks: List[Dict[str, Any]],
        language: str = "ar",
        chat_history: List[Dict[str, str]] = None,
        temperature: float = 0.6,
        context_window: int = 4000,
    ) -> AsyncGenerator[str, None]:
        """
        Stream chat response token by token.
        
        Yields:
            Response tokens as they're generated
        """
        try:
            # Build context
            context_parts = []
            for i, chunk in enumerate(context_chunks, 1):
                text = chunk.get("payload", {}).get("text", "")
                score = chunk.get("score", 0)
                context_parts.append(f"[{i}] (Relevance: {score:.2f})\n{text}")
            
            context = "\n\n---\n\n".join(context_parts)
            
            # Build prompt
            if language == "ar":
                prompt = f"""بناءً على السياق التالي فقط، أجب عن السؤال بشكل دقيق ومفصل.

🚨 قواعد صارمة جداً - لا تخرقها:
- اعتمد فقط على المعلومات الموجودة في السياق أدناه
- لا تخترع معلومات أو تعتمد على معرفتك العامة
- إذا كان السياق يتحدث عن قانون سعودي، لا تقل أنه مصري أو العكس
- انقل المعلومات كما هي في السياق دون تعديل
- إذا لم تجد المعلومة في السياق، قل: "لا يوجد معلومات كافية في القاعدة المعرفية"
- في نهاية إجابتك، اذكر النص الأصلي من المصدر تحت عنوان "📚 المصدر:"
- إذا كان النص في المصدر معكوس أو مشوه، صححه ليصبح مقروء مع الحفاظ على المعنى والمحتوى الأصلي

السياق المتاح:
{context}

السؤال: {query}

الإجابة المستندة إلى السياق (مع ذكر المصدر):"""
            else:
                prompt = f"""Based ONLY on the following context, answer the question accurately and in detail.

⚠️ Very Important:
- Rely only on information in the context below
- If you don't find the information in the context, say so clearly
- At the end of your answer, mention the original text from the source under "📚 Source:"

Context:
{context}

Question: {query}

Answer (with source at the end):"""
            
            # Prepare messages
            messages = []
            
            # System message
            if language == "ar":
                system_msg = """أنت مساعد ذكي متخصص في الإجابة عن الأسئلة بناءً فقط على المستندات المقدمة.

🚨 قواعد صارمة جداً - لا تخرقها أبداً:
1. اعتمد فقط وحصرياً على المعلومات الموجودة في السياق المقدم
2. ممنوع منعاً باتاً اختراع معلومات أو الاعتماد على معرفتك العامة
3. إذا لم تجد المعلومة في السياق، قل: "عذراً، لا يوجد معلومات كافية في القاعدة المعرفية للإجابة على هذا السؤال." ولا تذكر أي مصادر
4. في نهاية كل إجابة، اذكر النص الأصلي من المصدر تحت عنوان "📚 المصدر:"
5. إذا كان النص في المصدر معكوس أو مشوه، اقرأه بعناية وحاول فهمه، ثم صححه ليصبح مقروء مع الحفاظ على المعنى والمحتوى الأصلي
6. كن دقيقاً وأميناً في نقل المعلومات
7. لا تحاول تخمين أو استنتاج معلومات غير موجودة في السياق
8. انقل المعلومات كما هي في السياق دون تعديل أو تفسير خاطئ"""
            else:
                system_msg = """You are an intelligent assistant specialized in answering questions based ONLY on provided documents.

⚠️ Strict Rules (must follow):
1. Rely only and exclusively on information in the provided context
2. If there is no context or you don't find the information, say: "Sorry, there is not enough information in the knowledge base to answer this question."
3. Absolutely forbidden to make up information or rely on your general knowledge
4. At the end of each answer, mention the original text from the source under the heading "📚 Source:"
5. Be accurate and honest in conveying information"""
            
            messages.append({"role": "system", "content": system_msg})
            
            # Add history
            if chat_history:
                messages.extend(chat_history[-10:])
            
            # Add current query
            messages.append({"role": "user", "content": prompt})
            
            # Stream response
            logger.info(f"Starting streaming response with temperature={temperature}, context_window={context_window}")
            
            full_response = ""
            async for chunk in ollama_client.generate_chat_stream(
                messages=messages,
                temperature=temperature,
            ):
                if chunk:
                    full_response += chunk
                    yield chunk
            
            # Validate final response using intelligent validator
            validation_result = response_validator.validate_response(
                query=query,
                response=full_response,
                context_chunks=context_chunks,
                language=language
            )
            
            # Apply validation corrections
            if not validation_result.is_valid:
                logger.warning(f"Streaming response validation issues: {validation_result.issues}")
                
                # Generate corrected response
                corrected_response = response_validator.generate_corrected_response(
                    original_response=full_response,
                    context_chunks=context_chunks,
                    validation_result=validation_result,
                    query=query
                )
                
                # If correction is significantly different, yield it
                if len(corrected_response) > len(full_response) * 1.5:
                    yield f"\n\n--- إصلاح تلقائي ---\n{corrected_response}"
                    
        except Exception as e:
            logger.error(f"Streaming error: {e}")
            error_msg = "عذراً، حدث خطأ في توليد الإجابة." if language == "ar" else "Sorry, an error occurred while generating the response."
            yield error_msg


# Global instance
streaming_service = StreamingService()

