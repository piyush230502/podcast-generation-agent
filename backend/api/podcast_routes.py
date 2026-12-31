"""FastAPI Route Handlers (Async) — thin registration layer delegating logic to controllers."""

import logging
from fastapi import APIRouter, HTTPException, status

from controllers.podcast_controller import generate_podcast_async, get_system_status
from schemas.podcast import GenerationRequest, GenerationResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/podcast", tags=["podcast"])


# API endpoint that generates a podcast episode from the user's request
@router.post(
    "/generate",
    response_model=GenerationResponse,
    status_code=status.HTTP_200_OK,
    summary="Generate AI Podcast",
    description="Run research, draft dialogue, critique/revise, synthesize audio, and upload to Cloudinary asynchronously.",
)
async def generate_podcast_endpoint(request: GenerationRequest) -> GenerationResponse:
    try:
        return await generate_podcast_async(request)
    except Exception as exc:
        logger.exception("Podcast generation failed: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Podcast generation failed: {exc}",
        )


# API endpoint that returns which AI providers and storage options are ready
@router.get(
    "/status",
    summary="Check Configuration & System Status",
)
async def system_status_endpoint():
    return get_system_status()
