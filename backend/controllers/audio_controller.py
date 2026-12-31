"""Audio controller: synthesizes dialogue concurrently, stitches audio, and uploads to Cloudinary."""

import asyncio
import logging
import uuid
from pathlib import Path

from config.settings import settings
from utils.audio.parser import parse_podcast_script
from utils.audio.stitcher import stitch_audio_segments
from utils.audio.tts import get_tts_provider
from utils.storage.cloudinary_service import (
    is_cloudinary_configured,
    upload_audio_to_cloudinary_async,
)

logger = logging.getLogger(__name__)


# Turns the script into audio in parallel (faster), joins it, and uploads it if enabled
async def generate_podcast_audio_async(
    script: str,
    output_dir: Path | str | None = None,
    audio_format: str = "mp3",
    tts_provider_name: str | None = None,
    upload_to_cloudinary: bool = True,
) -> tuple[str | None, Path]:
    """Execute audio synthesis concurrently (asyncio) for high-throughput multi-user usage."""
    out_dir = Path(output_dir or settings.output_dir)
    temp_dir = out_dir / "temp_parts" / str(uuid.uuid4())
    temp_dir.mkdir(parents=True, exist_ok=True)

    parsed_lines = parse_podcast_script(script)
    if not parsed_lines:
        raise ValueError("Script parsing resulted in 0 dialogue lines. Cannot generate audio.")

    provider = get_tts_provider(tts_provider_name)
    logger.info("Async synthesizing %d dialogue lines concurrently with %s...", len(parsed_lines), type(provider).__name__)

    # Synthesize all dialogue lines concurrently
    tasks = []
    part_files: list[Path] = []
    for count, line in enumerate(parsed_lines):
        voice = provider.get_voice(count)
        part_filename = temp_dir / f"part-{count}.{audio_format.lower()}"
        part_files.append(part_filename)
        tasks.append(
            provider.asynthesize_line(
                text=line,
                voice=voice,
                output_path=part_filename,
                audio_format=audio_format,
            )
        )

    await asyncio.gather(*tasks)
    logger.info("All %d dialogue lines synthesized successfully.", len(part_files))

    # Stitch audio segments in non-blocking thread
    final_filename = out_dir / f"podcast_{uuid.uuid4().hex[:8]}.{audio_format.lower()}"
    final_audio_path = await asyncio.to_thread(
        stitch_audio_segments,
        audio_parts=part_files,
        output_filepath=final_filename,
        silence_duration_ms=200,
        audio_format=audio_format,
        cleanup_parts=True,
    )

    try:
        temp_dir.rmdir()
    except Exception:
        pass

    # Async Cloudinary upload
    cloudinary_url: str | None = None
    if upload_to_cloudinary:
        if is_cloudinary_configured():
            try:
                cloudinary_url = await upload_audio_to_cloudinary_async(
                    file_path=final_audio_path,
                    cleanup_local=False,
                )
            except Exception as err:
                logger.error("Async Cloudinary upload failed: %s. Local file is kept at %s", err, final_audio_path)
        else:
            logger.warning("Cloudinary credentials not set. Returning local audio file path.")

    return cloudinary_url, final_audio_path
