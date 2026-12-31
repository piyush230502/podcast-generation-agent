"""Edge-TTS provider (Free, high-quality, local/offline capable fallback) supporting native async."""

import asyncio
import logging
from pathlib import Path

from config.settings import settings
from utils.audio.tts.base import BaseTTSProvider

logger = logging.getLogger(__name__)


class EdgeTTSProvider(BaseTTSProvider):
    """Microsoft Edge-TTS provider requiring zero API keys."""

    # Picks the free Edge-TTS voice for Host 1 or Host 2
    def get_voice(self, speaker_index: int) -> str:
        if speaker_index % 2 == 0:
            return settings.edge_tts_voice_host1
        return settings.edge_tts_voice_host2

    # Creates speech audio for one line asynchronously using Edge-TTS
    async def asynthesize_line(
        self,
        text: str,
        voice: str,
        output_path: Path,
        audio_format: str = "mp3",
    ) -> Path:
        """Native async synthesis using edge-tts Communicate."""
        import edge_tts

        output_path.parent.mkdir(parents=True, exist_ok=True)
        communicate = edge_tts.Communicate(text, voice)
        await communicate.save(str(output_path))
        return output_path

    # Runs the async Edge-TTS call in a blocking way for sync callers
    def synthesize_line(
        self,
        text: str,
        voice: str,
        output_path: Path,
        audio_format: str = "mp3",
    ) -> Path:
        """Sync wrapper around async synthesis."""
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                import concurrent.futures
                with concurrent.futures.ThreadPoolExecutor() as pool:
                    pool.submit(lambda: asyncio.run(self.asynthesize_line(text, voice, output_path, audio_format))).result()
            else:
                loop.run_until_complete(self.asynthesize_line(text, voice, output_path, audio_format))
        except RuntimeError:
            asyncio.run(self.asynthesize_line(text, voice, output_path, audio_format))

        return output_path
