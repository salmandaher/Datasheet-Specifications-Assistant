from backend.app.config import settings
from backend.app.llm.base import BaseLLMClient
from backend.app.llm.openai_client import OpenAIClient
from backend.app.llm.mock_client import MockLLMClient

def get_llm_client() -> BaseLLMClient:
    if settings.OPENAI_API_KEY and settings.LLM_PROVIDER == "openai":
        return OpenAIClient()
    return MockLLMClient()

llm_client = get_llm_client()
