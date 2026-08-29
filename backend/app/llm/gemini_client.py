import json
from typing import List, Dict, Any, Optional
from google import genai
from google.genai import types
from backend.app.config import settings
from backend.app.llm.base import BaseLLMClient

class GeminiClient(BaseLLMClient):
    """Official Google GenAI SDK client for Gemini models and embeddings."""

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or settings.GEMINI_API_KEY
        if self.api_key:
            self.client = genai.Client(api_key=self.api_key)
        else:
            self.client = None
            
        self.embedding_model = "text-embedding-004"
        self.generation_model = "gemini-2.5-flash"

    def get_embedding(self, text: str) -> List[float]:
        """Generate text embedding vector via Google Gemini text-embedding-004."""
        if not self.client:
            raise ValueError("GEMINI_API_KEY is not configured.")
        try:
            res = self.client.models.embed_content(
                model=self.embedding_model,
                contents=text
            )
            # Extract embedding vector values
            if hasattr(res, "embedding") and hasattr(res.embedding, "values"):
                return list(res.embedding.values)
            elif isinstance(res, dict) and "embedding" in res:
                return res["embedding"]["values"]
            return [0.0] * 768
        except Exception as e:
            print(f"[Gemini Embedding Error] {e}")
            return [0.0] * 768

    def generate_json(self, prompt: str, schema: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Generate structured JSON response using Gemini 2.5 Flash."""
        if not self.client:
            raise ValueError("GEMINI_API_KEY is not configured.")
        
        try:
            config = types.GenerateContentConfig(
                response_mime_type="application/json"
            )
            res = self.client.models.generate_content(
                model=self.generation_model,
                contents=prompt,
                config=config
            )
            raw_text = res.text.strip()
            return json.loads(raw_text)
        except Exception as e:
            print(f"[Gemini Generation Error] {e}")
            raise e

    def generate_text(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """Generate text response via Gemini 2.5 Flash."""
        if not self.client:
            raise ValueError("GEMINI_API_KEY is not configured.")
            
        full_prompt = f"{system_prompt}\n\n{prompt}" if system_prompt else prompt
        try:
            res = self.client.models.generate_content(
                model=self.generation_model,
                contents=full_prompt
            )
            return res.text.strip()
        except Exception as e:
            print(f"[Gemini Text Generation Error] {e}")
            return f"Error generating answer with Gemini: {str(e)}"
