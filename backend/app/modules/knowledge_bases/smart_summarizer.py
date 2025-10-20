"""
Smart Document Summarizer
AI-powered summarization for documents and conversations
"""
from typing import Optional, List
from app.shared.ollama_client import ollama_client
from app.core.logger import logger


class SmartSummarizer:
    """
    AI-powered summarization service.
    Creates concise, accurate summaries.
    """
    
    @staticmethod
    async def summarize_document(
        text: str,
        language: str = "ar",
        max_length: int = 500,
    ) -> str:
        """
        Generate document summary.
        
        Args:
            text: Document text
            language: Summary language
            max_length: Maximum summary length
            
        Returns:
            Summary text
        """
        try:
            if language == "ar":
                system_msg = "أنت خبير في تلخيص النصوص بشكل دقيق وموجز."
                prompt = f"""لخص النص التالي في {max_length} حرف كحد أقصى:

النص:
{text[:5000]}

الملخص:"""
            else:
                system_msg = "You are an expert at summarizing text accurately and concisely."
                prompt = f"""Summarize the following text in maximum {max_length} characters:

Text:
{text[:5000]}

Summary:"""
            
            messages = [
                {"role": "system", "content": system_msg},
                {"role": "user", "content": prompt}
            ]
            
            summary = await ollama_client.generate_chat_response(
                messages=messages,
                temperature=0.3,
                max_tokens=200,
            )
            
            logger.info("Generated document summary")
            return summary.strip()
            
        except Exception as e:
            logger.error(f"Summarization failed: {e}")
            return text[:max_length] + "..."
    
    @staticmethod
    async def summarize_conversation(
        messages: List[str],
        language: str = "ar",
    ) -> str:
        """
        Generate conversation summary.
        
        Args:
            messages: List of messages
            language: Summary language
            
        Returns:
            Conversation summary
        """
        try:
            conversation_text = "\n".join(messages[:20])  # Last 20 messages
            
            if language == "ar":
                system_msg = "أنت خبير في تلخيص المحادثات."
                prompt = f"""لخص المحادثة التالية في جملة أو جملتين:

المحادثة:
{conversation_text}

الملخص:"""
            else:
                system_msg = "You are an expert at summarizing conversations."
                prompt = f"""Summarize the following conversation in one or two sentences:

Conversation:
{conversation_text}

Summary:"""
            
            messages_list = [
                {"role": "system", "content": system_msg},
                {"role": "user", "content": prompt}
            ]
            
            summary = await ollama_client.generate_chat_response(
                messages=messages_list,
                temperature=0.3,
                max_tokens=100,
            )
            
            logger.info("Generated conversation summary")
            return summary.strip()
            
        except Exception as e:
            logger.error(f"Conversation summarization failed: {e}")
            return "محادثة حول مواضيع متعددة" if language == "ar" else "Conversation about various topics"
    
    @staticmethod
    async def extract_key_points(
        text: str,
        language: str = "ar",
        max_points: int = 5,
    ) -> List[str]:
        """
        Extract key points from text.
        
        Args:
            text: Input text
            language: Language
            max_points: Maximum number of points
            
        Returns:
            List of key points
        """
        try:
            if language == "ar":
                system_msg = "أنت خبير في استخراج النقاط الرئيسية من النصوص."
                prompt = f"""استخرج أهم {max_points} نقاط رئيسية من النص التالي:

النص:
{text[:3000]}

النقاط الرئيسية (نقطة واحدة في كل سطر):"""
            else:
                system_msg = "You are an expert at extracting key points from text."
                prompt = f"""Extract the top {max_points} key points from the following text:

Text:
{text[:3000]}

Key points (one per line):"""
            
            messages = [
                {"role": "system", "content": system_msg},
                {"role": "user", "content": prompt}
            ]
            
            response = await ollama_client.generate_chat_response(
                messages=messages,
                temperature=0.3,
                max_tokens=300,
            )
            
            # Parse key points
            points = []
            for line in response.split('\n'):
                line = line.strip()
                # Remove bullet points and numbers
                line = line.lstrip('•-*0123456789. ')
                if line and len(line) > 5:
                    points.append(line)
            
            logger.info(f"Extracted {len(points)} key points")
            return points[:max_points]
            
        except Exception as e:
            logger.error(f"Key point extraction failed: {e}")
            return []


# Global instance
smart_summarizer = SmartSummarizer()

