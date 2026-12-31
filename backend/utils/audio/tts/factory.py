"""TTS Factory to instantiate selected Text-to-Speech provider."""

import logging

from config.settings import settings
from utils.audio.tts.base import BaseTTSProvider

logger = logging.getLogger(__name__)


# Creates and returns the selected text-to-speech provider (Google, ElevenLabs, or Edge)
def get_tts_provider(provider_name: str | None = None) -> BaseTTSProvider:
    """Return a TTS provider instance based on provider name.
    
    Supported: 'google', 'elevenlabs', 'edge'
    """
    name = (provider_name or settings.default_tts_provider).lower()

    if name in ("google", "gcp"):
        from utils.audio.tts.google_tts import GoogleTTSProvider
        return GoogleTTSProvider()
    elif name == "elevenlabs":
        from utils.audio.tts.elevenlabs_tts import ElevenLabsTTSProvider
        return ElevenLabsTTSProvider()
    elif name in ("edge", "edgetts", "local"):
        from utils.audio.tts.edge_tts_provider import EdgeTTSProvider
        return EdgeTTSProvider()

    raise ValueError(
        f"Unsupported TTS provider: '{name}'. Choose from: 'google', 'elevenlabs', 'edge'."
    )
