"""Pydantic schemas for data validation and structured tool outputs."""

from typing import Literal
from pydantic import BaseModel, Field


class ResearchItem(BaseModel):
    """Structured evidence item returned by research tools."""
    title: str = Field(description="Title of publication, article, or document")
    summary: str = Field(description="Summary or abstract of the relevant content")
    source: Literal["arxiv", "pubmed", "wikipedia", "web"] = Field(description="Data source")
    url: str | None = Field(default=None, description="Direct URL to article or DOI")
    published_date: str | None = Field(default=None, description="Publication date or year")
    authors: list[str] = Field(default_factory=list, description="Authors or contributors")


class ResearchResult(BaseModel):
    """Container for multiple research items."""
    query: str
    items: list[ResearchItem] = Field(default_factory=list)


class PodcastDialogueLine(BaseModel):
    """Single line of alternating host dialogue."""
    speaker: Literal["Host 1", "Host 2"]
    text: str


class GenerationRequest(BaseModel):
    """API or CLI request payload to generate a podcast."""
    topic: str = Field(..., min_length=3, description="Topic of the podcast")
    max_revisions: int = Field(default=2, ge=1, le=5, description="Maximum critique revisions")
    max_searches: int = Field(default=3, ge=1, le=10, description="Searches per revision loop")
    llm_provider: Literal["google", "openai", "nvidia"] | None = Field(
        default=None, description="LLM provider override"
    )
    llm_model: str | None = Field(default=None, description="LLM model name override")
    tts_provider: Literal["google", "elevenlabs", "nvidia", "edge"] | None = Field(
        default=None, description="TTS provider override"
    )
    audio_format: Literal["mp3", "wav"] = Field(default="mp3", description="Audio file format")
    upload_cloudinary: bool = Field(
        default=True, description="Upload synthesized audio to Cloudinary"
    )


class GenerationResponse(BaseModel):
    """Response returned upon podcast generation."""
    thread_id: str
    topic: str
    outline: str
    script: str
    dialogue_lines: list[str]
    audio_url: str | None = None
    local_audio_path: str | None = None
    audio_format: str
    revisions_completed: int
    status: str = "completed"
