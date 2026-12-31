"""Base abstract TTS Provider class supporting Sync and Async synthesis."""

import asyncio
from abc import ABC, abstractmethod
from pathlib import Path


class BaseTTSProvider(ABC):
    """Abstract interface for multi-provider Text-to-Speech synthesis."""

    # Returns the voice name or ID for Host 1 (even) or Host 2 (odd)
    @abstractmethod
    def get_voice(self, speaker_index: int) -> str:
        """Return the voice identifier/name for the given speaker (0 for Host 1, 1 for Host 2)."""
        pass

    # Converts one line of text into an audio file (blocking/sync version)
    @abstractmethod
    def synthesize_line(
        self,
        text: str,
        voice: str,
        output_path: Path,
        audio_format: str = "mp3",
    ) -> Path:
        """Synthesize a single dialogue line to an audio file (Sync)."""
        pass

    # Converts one line of text into an audio file without blocking other tasks
    async def asynthesize_line(
        self,
        text: str,
        voice: str,
        output_path: Path,
        audio_format: str = "mp3",
    ) -> Path:
        """Synthesize a single dialogue line asynchronously."""
        return await asyncio.to_thread(
            self.synthesize_line,
            text,
            voice,
            output_path,
            audio_format,
        )
