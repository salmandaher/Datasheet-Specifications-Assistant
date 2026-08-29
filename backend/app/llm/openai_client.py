import json
import httpx
from typing import List, Dict, Any, Optional
from backend.app.config import settings
from backend.app.llm.base import BaseLLMClient

class OpenAIClient(BaseLLMClient):
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or settings.OPENAI_API_KEY
        self.base_url = "https://api.openai.com/v1"
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

    def get_embedding(self, text: str) -> List[float]:
        if not self.api_key:
            from backend.app.llm.mock_client import MockLLMClient
            return MockLLMClient().get_embedding(text)
            
        url = f"{self.base_url}/embeddings"
        payload = {
            "model": settings.EMBEDDING_MODEL,
            "input": text
        }
        with httpx.Client(timeout=30.0) as client:
            resp = client.post(url, headers=self.headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
            return data["data"][0]["embedding"]

    def generate_json(self, prompt: str, schema: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        if not self.api_key:
            from backend.app.llm.mock_client import MockLLMClient
            return MockLLMClient().generate_json(prompt, schema)

        url = f"{self.base_url}/chat/completions"
        payload = {
            "model": settings.CHAT_MODEL,
            "messages": [
                {"role": "system", "content": "You are a hardware datasheet spec extraction expert. Output strict valid JSON only."},
                {"role": "user", "content": prompt}
            ],
            "response_format": {"type": "json_object"}
        }
        with httpx.Client(timeout=45.0) as client:
            resp = client.post(url, headers=self.headers, json=payload)
            resp.raise_for_status()
            content = resp.json()["choices"][0]["message"]["content"]
            return json.loads(content)

    def generate_text(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        if not self.api_key:
            from backend.app.llm.mock_client import MockLLMClient
            return MockLLMClient().generate_text(prompt, system_prompt)

        url = f"{self.base_url}/chat/completions"
        sys_msg = system_prompt or "You are a hardware datasheet engineering assistant. Answer strictly based on the provided context."
        payload = {
            "model": settings.CHAT_MODEL,
            "messages": [
                {"role": "system", "content": sys_msg},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.1
        }
        with httpx.Client(timeout=60.0) as client:
            resp = client.post(url, headers=self.headers, json=payload)
            resp.raise_for_status()
            return resp.json()["choices"][0]["message"]["content"]
