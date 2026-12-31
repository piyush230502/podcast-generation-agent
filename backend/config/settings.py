"""Configuration module for podcast agent using Pydantic Settings."""

import os
from pathlib import Path
from typing import Literal
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# Resolve backend/.env regardless of the caller's working directory (e.g. Streamlit at repo root).
_BACKEND_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(_BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Provider Selections
    default_llm_provider: Literal["google", "openai", "nvidia"] = Field(
        default="google", description="Default LLM provider"
    )
    default_llm_model: str = Field(
        default="gemini-2.5-flash", description="Default model name for the selected LLM provider"
    )
    default_tts_provider: Literal["google", "elevenlabs", "nvidia", "edge"] = Field(
        default="edge", description="Default TTS provider"
    )
    default_audio_format: Literal["mp3", "wav"] = Field(
        default="mp3", description="Default output audio format"
    )

    # Google / Vertex AI
    gemini_api_key: str | None = Field(default=None, alias="GEMINI_API_KEY")
    google_api_key: str | None = Field(default=None, alias="GOOGLE_API_KEY")
    google_cloud_project: str | None = Field(default=None, alias="GOOGLE_CLOUD_PROJECT")
    google_cloud_region: str = Field(default="us-central1", alias="GOOGLE_CLOUD_REGION")
    google_application_credentials: str | None = Field(
        default=None, alias="GOOGLE_APPLICATION_CREDENTIALS"
    )

    # OpenAI
    openai_api_key: str | None = Field(default=None, alias="OPENAI_API_KEY")
    openai_model: str = Field(default="gpt-4o", alias="OPENAI_MODEL")

    # NVIDIA NIM
    nvidia_api_key: str | None = Field(default=None, alias="NVIDIA_API_KEY")
    nvidia_model: str = Field(default="meta/llama-3.1-70b-instruct", alias="NVIDIA_MODEL")

    # ElevenLabs TTS
    elevenlabs_api_key: str | None = Field(default=None, alias="ELEVENLABS_API_KEY")
    elevenlabs_voice_host1: str = Field(default="21m00Tcm4TlvDq8ikWAM")
    elevenlabs_voice_host2: str = Field(default="AZnzlk1XvdvUeBnXmlld")

    # Google Cloud TTS
    google_tts_voice_host1: str = Field(default="en-US-Chirp3-HD-Aoede")
    google_tts_voice_host2: str = Field(default="en-US-Chirp3-HD-Puck")

    # Edge-TTS (Free local fallback)
    edge_tts_voice_host1: str = Field(default="en-US-ChristopherNeural")
    edge_tts_voice_host2: str = Field(default="en-US-JennyNeural")

    # Cloudinary
    cloudinary_cloud_name: str | None = Field(default=None, alias="CLOUDINARY_CLOUD_NAME")
    cloudinary_api_key: str | None = Field(default=None, alias="CLOUDINARY_API_KEY")
    cloudinary_api_secret: str | None = Field(default=None, alias="CLOUDINARY_API_SECRET")
    cloudinary_secure_url: bool = Field(default=True, alias="CLOUDINARY_SECURE_URL")

    # MongoDB Checkpointer
    mongodb_uri: str | None = Field(default=None, alias="MONGODB_URI")
    mongodb_db_name: str = Field(default="podcast_agent_db", alias="MONGODB_DB_NAME")
    mongodb_collection_name: str = Field(default="checkpoints", alias="MONGODB_COLLECTION_NAME")

    # General
    output_dir: Path = Field(default=Path("output"), alias="OUTPUT_DIR")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")

    # Returns the Gemini API key from settings or environment variables
    @property
    def effective_gemini_api_key(self) -> str | None:
        return self.gemini_api_key or self.google_api_key or os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")


settings = Settings()
