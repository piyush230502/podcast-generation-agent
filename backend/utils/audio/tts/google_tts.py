"""Google Cloud Text-to-Speech (Chirp 3 HD) provider."""

import logging
from pathlib import Path

from config.settings import settings
from utils.audio.tts.base import BaseTTSProvider

logger = logging.getLogger(__name__)


class GoogleTTSProvider(BaseTTSProvider):
    """Google Cloud TTS provider using Chirp 3 HD voices."""

    # Sets up the Google Cloud Text-to-Speech client
    def __init__(self) -> None:
        from google.api_core import client_options
        from google.cloud import texttospeech

        opts = None
        if settings.google_cloud_project:
            opts = client_options.ClientOptions(quota_project_id=settings.google_cloud_project)

        self.client = texttospeech.TextToSpeechClient(client_options=opts)
        self.texttospeech = texttospeech

    # Picks the Google Cloud voice name for Host 1 or Host 2
    def get_voice(self, speaker_index: int) -> str:
        if speaker_index % 2 == 0:
            return settings.google_tts_voice_host1
        return settings.google_tts_voice_host2

    # Creates speech audio for one line using Google Cloud TTS and saves it to a file
    def synthesize_line(
        self,
        text: str,
        voice: str,
        output_path: Path,
        audio_format: str = "mp3",
    ) -> Path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        synthesis_input = self.texttospeech.SynthesisInput(text=text)

        voice_params = self.texttospeech.VoiceSelectionParams(
            language_code="en-US",
            name=voice,
        )

        encoding = (
            self.texttospeech.AudioEncoding.LINEAR16
            if audio_format.lower() == "wav"
            else self.texttospeech.AudioEncoding.MP3
        )

        audio_config = self.texttospeech.AudioConfig(audio_encoding=encoding)

        response = self.client.synthesize_speech(
            input=synthesis_input,
            voice=voice_params,
            audio_config=audio_config,
        )

        output_path.write_bytes(response.audio_content)
        return output_path
