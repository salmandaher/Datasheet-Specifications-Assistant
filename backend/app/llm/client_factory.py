from backend.app.config import settings
from backend.app.llm.base import BaseLLMClient
from backend.app.llm.openai_client import OpenAIClient
from backend.app.llm.gemini_client import GeminiClient
from backend.app.llm.mock_client import MockLLMClient

def get_llm_client() -> BaseLLMClient:
    provider = settings.LLM_PROVIDER.lower()
    
    if provider == "gemini" or (settings.GEMINI_API_KEY and provider != "openai"):
        print("[LLM Client] Using Google Gemini API provider.")
        return GeminiClient()
    elif provider == "openai" and settings.OPENAI_API_KEY:
        print("[LLM Client] Using OpenAI API provider.")
        return OpenAIClient()
    
    print("[LLM Client] Using local Mock LLM provider.")
    return MockLLMClient()

llm_client = get_llm_client()
