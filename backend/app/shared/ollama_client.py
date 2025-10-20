"""
Ollama Client for LLM Interactions
"""
from typing import List, Dict, Any, Optional, AsyncGenerator
import httpx
import json

from app.core.config import settings
from app.core.logger import logger


class OllamaClient:
    """Ollama API client for local LLM."""
    
    def __init__(self):
        self.base_url = settings.OLLAMA_BASE_URL
        self.chat_model = settings.OLLAMA_CHAT_MODEL
        self.embedding_model = settings.OLLAMA_EMBEDDING_MODEL
        self.timeout = settings.OLLAMA_TIMEOUT
        logger.info(f"Ollama client initialized with base URL: {self.base_url}")
    
    async def generate_chat_response(
        self,
        messages: List[Dict[str, str]],
        stream: bool = False,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
    ) -> str:
        """Generate chat response from Ollama."""
        url = f"{self.base_url}/api/chat"
        
        payload = {
            "model": self.chat_model,
            "messages": messages,
            "stream": stream,
            "options": {
                "temperature": temperature,
            }
        }
        
        if max_tokens:
            payload["options"]["num_predict"] = max_tokens
        
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(url, json=payload)
                response.raise_for_status()
                
                result = response.json()
                return result.get("message", {}).get("content", "")
                
        except Exception as e:
            logger.error(f"Error generating chat response: {e}")
            raise Exception(f"Failed to generate response from Ollama: {str(e)}")
    
    async def generate_chat_stream(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
    ) -> AsyncGenerator[str, None]:
        """Generate streaming chat response from Ollama."""
        url = f"{self.base_url}/api/chat"
        
        payload = {
            "model": self.chat_model,
            "messages": messages,
            "stream": True,
            "options": {
                "temperature": temperature,
            }
        }
        
        if max_tokens:
            payload["options"]["num_predict"] = max_tokens
        
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                async with client.stream("POST", url, json=payload) as response:
                    response.raise_for_status()
                    
                    async for line in response.aiter_lines():
                        if line.strip():
                            try:
                                data = json.loads(line)
                                if "message" in data and "content" in data["message"]:
                                    content = data["message"]["content"]
                                    if content:
                                        yield content
                            except json.JSONDecodeError:
                                continue
                                
        except Exception as e:
            logger.error(f"Error in streaming chat response: {e}")
            raise Exception(f"Failed to stream response from Ollama: {str(e)}")
    
    async def generate_embeddings(
        self,
        texts: List[str],
    ) -> List[List[float]]:
        """Generate embeddings for texts."""
        url = f"{self.base_url}/api/embeddings"
        
        embeddings = []
        
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                for text in texts:
                    payload = {
                        "model": self.embedding_model,
                        "prompt": text,
                    }
                    
                    response = await client.post(url, json=payload)
                    response.raise_for_status()
                    
                    result = response.json()
                    embedding = result.get("embedding", [])
                    embeddings.append(embedding)
            
            return embeddings
            
        except Exception as e:
            logger.error(f"Error generating embeddings: {e}")
            raise Exception(f"Failed to generate embeddings from Ollama: {str(e)}")


# Global instance
ollama_client = OllamaClient()

