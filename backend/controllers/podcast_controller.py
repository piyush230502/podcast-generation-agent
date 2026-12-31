"""Podcast controller coordinating async end-to-end generation and system status."""

import logging
import uuid
from typing import Any, Callable

from config.settings import settings
from controllers.audio_controller import generate_podcast_audio_async
from controllers.graph.workflow import build_podcast_graph
from schemas.podcast import GenerationRequest, GenerationResponse
from utils.audio.parser import parse_podcast_script
from utils.llm import get_llm
from utils.storage.cloudinary_service import is_cloudinary_configured

logger = logging.getLogger(__name__)


# Returns a summary of which LLM, TTS, and storage services are configured
def get_system_status() -> dict[str, Any]:
    """Return provider readiness, storage status, and configured defaults."""
    return {
        "providers": {
            "google_llm_ready": bool(settings.effective_gemini_api_key or settings.google_cloud_project),
            "openai_llm_ready": bool(settings.openai_api_key),
            "nvidia_llm_ready": bool(settings.nvidia_api_key),
            "google_tts_ready": bool(settings.google_application_credentials or settings.google_cloud_project),
            "elevenlabs_tts_ready": bool(settings.elevenlabs_api_key),
            "edge_tts_ready": True,
        },
        "storage": {
            "cloudinary_configured": is_cloudinary_configured(),
            "mongodb_configured": bool(settings.mongodb_uri),
        },
        "defaults": {
            "llm_provider": settings.default_llm_provider,
            "llm_model": settings.default_llm_model,
            "tts_provider": settings.default_tts_provider,
            "audio_format": settings.default_audio_format,
        },
    }


# Runs the full podcast creation flow asynchronously for multiple users at once
async def generate_podcast_async(
    request: GenerationRequest,
    thread_id: str | None = None,
    on_node_callback: Callable[[str, Any], None] | None = None,
) -> GenerationResponse:
    """Execute complete end-to-end podcast creation asynchronously for multi-user web/API load."""
    tid = thread_id or str(uuid.uuid4())
    logger.info("Starting async podcast generation for topic: '%s' (Thread ID: %s)", request.topic, tid)

    model = get_llm(
        provider=request.llm_provider,
        model_name=request.llm_model,
    )

    graph = build_podcast_graph(model=model)

    initial_state = {
        "task": request.topic,
        "revision_number": 1,
        "max_revisions": request.max_revisions,
        "search_count": 0,
        "max_searches": request.max_searches,
        "content": [],
        "queries": [],
        "tool_calls": [],
    }

    config = {"configurable": {"thread_id": tid}}
    final_state: dict[str, Any] = {}

    async for event in graph.astream(initial_state, config):
        for node_name, state_update in event.items():
            logger.info("Executed Async Node: %s", node_name)
            final_state.update(state_update)
            if on_node_callback:
                on_node_callback(node_name, state_update)

    outline = final_state.get("outline", "")
    script = final_state.get("draft", "")
    revisions_completed = final_state.get("revision_number", 1) - 1

    if not script:
        raise RuntimeError("Podcast generation ended without a final script draft.")

    parsed_lines = parse_podcast_script(script)

    logger.info("Async synthesizing audio for %d dialogue lines...", len(parsed_lines))
    cloudinary_url, local_audio_path = await generate_podcast_audio_async(
        script=script,
        audio_format=request.audio_format,
        tts_provider_name=request.tts_provider,
        upload_to_cloudinary=request.upload_cloudinary,
    )

    return GenerationResponse(
        thread_id=tid,
        topic=request.topic,
        outline=outline,
        script=script,
        dialogue_lines=parsed_lines,
        audio_url=cloudinary_url,
        # Resolve to an absolute path so callers outside backend/ (e.g. Streamlit app.py) can read it.
        local_audio_path=str(local_audio_path.resolve()) if local_audio_path else None,
        audio_format=request.audio_format,
        revisions_completed=revisions_completed,
        status="completed",
    )
