from app.core.config import get_settings
from app.providers.gemini_provider import GeminiLLMProvider
from app.providers.llm_base import LLMProvider
from app.providers.mock_llm_provider import MockLLMProvider
from app.providers.openai_llm_provider import OpenAILLMProvider
from app.providers.faster_whisper_provider import FasterWhisperSTTProvider
from app.providers.mock_stt_provider import MockSTTProvider
from app.providers.openai_stt_provider import OpenAISTTProvider
from app.providers.stt_base import STTProvider


def get_llm_provider(provider_override: str | None = None) -> LLMProvider:
    settings = get_settings()
    choice = (provider_override or settings.LLM_PROVIDER).lower()
    if choice == "gemini" and settings.GEMINI_API_KEY:
        return GeminiLLMProvider()
    if choice == "openai" and settings.OPENAI_API_KEY:
        return OpenAILLMProvider()
    return MockLLMProvider()


def get_stt_provider(provider_override: str | None = None) -> STTProvider:
    settings = get_settings()
    choice = (provider_override or settings.STT_PROVIDER).lower()
    if choice == "openai" and settings.OPENAI_API_KEY:
        return OpenAISTTProvider()
    if choice == "faster_whisper":
        try:
            import faster_whisper  # noqa: F401
            return FasterWhisperSTTProvider()
        except ImportError:
            return MockSTTProvider()
    return MockSTTProvider()
