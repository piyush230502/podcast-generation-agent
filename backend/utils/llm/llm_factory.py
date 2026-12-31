"""LLM Provider Factory supporting Google, OpenAI, and NVIDIA NIM."""

import logging
from typing import Any
from langchain_core.language_models.chat_models import BaseChatModel

from config.settings import settings

logger = logging.getLogger(__name__)


# Creates and returns the AI chat model for Google, OpenAI, or NVIDIA
def get_llm(
    provider: str | None = None,
    model_name: str | None = None,
    ##temperature: float = 0.0,
    **kwargs: Any,
) -> BaseChatModel:
    """Instantiate and return a ChatModel based on provider name.
    
    Supported providers: 'google', 'openai', 'nvidia'
    """
    provider = (provider or settings.default_llm_provider).lower()

    if provider == "google":
        from langchain_google_genai import ChatGoogleGenerativeAI

        model = model_name or settings.default_llm_model
        api_key = settings.effective_gemini_api_key
        
        # Check if Vertex AI should be used
        if settings.google_cloud_project and not api_key:
            logger.info("Initializing Vertex AI Gemini model: %s in project %s", model, settings.google_cloud_project)
            return ChatGoogleGenerativeAI(
                model=model,
                project=settings.google_cloud_project,
                location=settings.google_cloud_region,
                vertexai=True,
                ##temperature=temperature,
                **kwargs,
            )
        
        if not api_key:
            logger.warning("No GEMINI_API_KEY found in config or environment. Initialization may fail if credentials are not configured in environment.")

        logger.info("Initializing Google AI Studio Gemini model: %s", model)
        return ChatGoogleGenerativeAI(
            model=model,
            google_api_key=api_key,
            ##temperature=temperature,
            **kwargs,
        )

    elif provider == "openai":
        from langchain_openai import ChatOpenAI

        model = model_name or settings.openai_model
        api_key = settings.openai_api_key
        if not api_key:
            logger.warning("No OPENAI_API_KEY found in config or environment.")

        logger.info("Initializing OpenAI model: %s", model)
        return ChatOpenAI(
            model=model,
            api_key=api_key,
            ##temperature=temperature,
            **kwargs,
        )

    elif provider == "nvidia":
        from langchain_nvidia_ai_endpoints import ChatNVIDIA

        model = model_name or settings.nvidia_model
        api_key = settings.nvidia_api_key
        if not api_key:
            logger.warning("No NVIDIA_API_KEY found in config or environment.")

        logger.info("Initializing NVIDIA NIM model: %s", model)
        return ChatNVIDIA(
            model=model,
            api_key=api_key,
            ##temperature=temperature,
            **kwargs,
        )

    raise ValueError(
        f"Unsupported LLM provider: '{provider}'. Supported providers are: google, openai, nvidia."
    )
