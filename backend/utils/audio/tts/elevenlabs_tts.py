"""ElevenLabs Text-to-Speech provider."""

import logging
from pathlib import Path

from config.settings import settings
from utils.audio.tts.base import BaseTTSProvider

logger = logging.getLogger(__name__)


class ElevenLabsTTSProvider(BaseTTSProvider):
    """ElevenLabs TTS provider."""

    # Creates the ElevenLabs client using the API key from settings
    def __init__(self) -> None:
        from elevenlabs.client import ElevenLabs

        api_key = settings.elevenlabs_api_key
        if not api_key:
            raise ValueError("ELEVENLABS_API_KEY must be set in your .env to use ElevenLabs TTS.")
        self.client = ElevenLabs(api_key=api_key)

    # Picks the ElevenLabs voice ID for Host 1 or Host 2
    def get_voice(self, speaker_index: int) -> str:
        if speaker_index % 2 == 0:
            return settings.elevenlabs_voice_host1
        return settings.elevenlabs_voice_host2

    # Creates speech audio for one line using ElevenLabs and saves it to a file
    def synthesize_line(
        self,
        text: str,
        voice: str,
        output_path: Path,
        audio_format: str = "mp3",
    ) -> Path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        fmt = "mp3_44100_128" if audio_format.lower() == "mp3" else "wav_44100"
        
        audio_stream = self.client.text_to_speech.convert(
            voice_id=voice,
            text=text,
            output_format=fmt,
        )

        with open(output_path, "wb") as f:
            for chunk in audio_stream:
                f.write(chunk)
        return output_path
