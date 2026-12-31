"""Cloudinary audio upload service for generating downloadable CDN URLs (Sync & Async)."""

import asyncio
import logging
from pathlib import Path
import cloudinary
import cloudinary.uploader

from config.settings import settings
from utils.tools.rate_limiter import async_retry_with_backoff, retry_with_backoff

logger = logging.getLogger(__name__)


# Returns True if all three Cloudinary settings are filled in
def is_cloudinary_configured() -> bool:
    """Check if all required Cloudinary environment variables are set."""
    return bool(
        settings.cloudinary_cloud_name
        and settings.cloudinary_api_key
        and settings.cloudinary_api_secret
    )


# Loads Cloudinary credentials into the SDK before uploading
def configure_cloudinary() -> None:
    """Configure Cloudinary SDK credentials."""
    if not is_cloudinary_configured():
        raise ValueError(
            "Cloudinary is not fully configured. Please set CLOUDINARY_CLOUD_NAME, "
            "CLOUDINARY_API_KEY, and CLOUDINARY_API_SECRET in your .env file."
        )

    cloudinary.config(
        cloud_name=settings.cloudinary_cloud_name,
        api_key=settings.cloudinary_api_key,
        api_secret=settings.cloudinary_api_secret,
        secure=settings.cloudinary_secure_url,
    )


# Uploads a file directly to Cloudinary with automatic retries on failure
@retry_with_backoff(max_attempts=3, min_seconds=2.0, max_seconds=10.0)
def _upload_raw(file_path: str, folder: str) -> dict:
    return cloudinary.uploader.upload(
        file_path,
        resource_type="video",
        folder=folder,
        use_filename=True,
        unique_filename=True,
    )


# Uploads the podcast audio to Cloudinary and returns its public download URL
def upload_audio_to_cloudinary(
    file_path: Path | str,
    folder: str = "podcast_episodes",
    cleanup_local: bool = False,
) -> str:
    """Upload synthesized audio file to Cloudinary synchronously with retries."""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Audio file to upload does not exist: {path}")

    configure_cloudinary()
    logger.info("Uploading audio file '%s' (%d bytes) to Cloudinary folder '%s'...", path.name, path.stat().st_size, folder)

    response = _upload_raw(str(path), folder)

    url = response.get("secure_url") or response.get("url")
    if not url:
        raise RuntimeError(f"Cloudinary upload succeeded but no URL returned in response: {response}")

    logger.info("Audio successfully uploaded to Cloudinary: %s", url)

    if cleanup_local:
        try:
            path.unlink(missing_ok=True)
            logger.info("Cleaned up local file: %s", path)
        except Exception as err:
            logger.warning("Could not delete local file '%s': %s", path, err)

    return url


# Runs the Cloudinary upload in the background thread with automatic retries
async def upload_audio_to_cloudinary_async(
    file_path: Path | str,
    folder: str = "podcast_episodes",
    cleanup_local: bool = False,
) -> str:
    """Upload synthesized audio file to Cloudinary asynchronously with non-blocking execution and retries."""
    logger.info("Starting async Cloudinary upload for %s", file_path)
    return await async_retry_with_backoff(
        asyncio.to_thread,
        upload_audio_to_cloudinary,
        file_path,
        folder,
        cleanup_local,
        max_attempts=3,
        min_seconds=2.0,
        max_seconds=10.0,
    )
