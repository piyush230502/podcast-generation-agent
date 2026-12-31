"""Audio stitcher: concatenates dialogue audio parts with silence padding and exports MP3/WAV."""

import logging
from pathlib import Path
from pydub import AudioSegment

logger = logging.getLogger(__name__)

# Configure ffmpeg path automatically using imageio-ffmpeg if needed
try:
    import imageio_ffmpeg
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    AudioSegment.converter = ffmpeg_exe
    logger.debug("Configured AudioSegment converter from imageio-ffmpeg: %s", ffmpeg_exe)
except Exception as err:
    logger.debug("imageio-ffmpeg not used: %s", err)


# Joins separate audio clips into one podcast file with short pauses in between
def stitch_audio_segments(
    audio_parts: list[Path | str],
    output_filepath: Path | str,
    silence_duration_ms: int = 200,
    audio_format: str = "mp3",
    cleanup_parts: bool = True,
) -> Path:
    """Concatenate audio parts with inter-dialogue silence padding.
    
    Args:
        audio_parts: List of individual dialogue audio files.
        output_filepath: Target destination for the stitched audio.
        silence_duration_ms: Padding silence duration in milliseconds (default 200ms).
        audio_format: 'mp3' or 'wav'.
        cleanup_parts: If True, delete individual part files after combining.
        
    Returns:
        Path to the generated combined audio file.
    """
    output_path = Path(output_filepath)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    if not audio_parts:
        raise ValueError("Cannot stitch audio: audio_parts list is empty.")

    logger.info("Stitching %d audio parts into '%s' (format: %s)...", len(audio_parts), output_path.name, audio_format)

    # Initialize audio segment with initial silence
    full_audio = AudioSegment.silent(duration=silence_duration_ms)
    silence = AudioSegment.silent(duration=silence_duration_ms)

    for part in audio_parts:
        part_path = Path(part)
        if not part_path.exists():
            logger.warning("Audio part file not found, skipping: %s", part_path)
            continue
        
        sound = AudioSegment.from_file(str(part_path))
        full_audio += sound + silence

        if cleanup_parts:
            try:
                part_path.unlink(missing_ok=True)
            except Exception as e:
                logger.warning("Failed to remove temporary part file %s: %s", part_path, e)

    # Export final audio file
    fmt = audio_format.lower()
    full_audio.export(str(output_path), format=fmt)
    logger.info("Successfully stitched and exported podcast audio: %s (%d bytes)", output_path, output_path.stat().st_size)
    return output_path
