# API and Command Reference

This reference follows the current FastAPI, Pydantic, and Typer code under backend/.

## REST API

Start the server from the backend directory:

    cd backend
    uv run uvicorn main:app --reload --host 0.0.0.0 --port 8000

Base URL: http://localhost:8000

FastAPI serves interactive OpenAPI documentation at /docs and ReDoc at /redoc.

### Health

    GET /health

Successful response:

    {
      "status": "ok",
      "service": "podcast-agent"
    }

### Provider and storage status

    GET /api/v1/podcast/status

The response reports readiness for Google, OpenAI, and NVIDIA LLMs; Google, ElevenLabs, and Edge TTS; Cloudinary and MongoDB configuration; and configured defaults. It does not report NVIDIA TTS readiness.

### Generate a podcast

    POST /api/v1/podcast/generate
    Content-Type: application/json

Example request:

    {
      "topic": "How biomimicry changes underwater robot propulsion",
      "max_revisions": 2,
      "max_searches": 3,
      "llm_provider": "google",
      "llm_model": "gemini-2.5-flash",
      "tts_provider": "edge",
      "audio_format": "mp3",
      "upload_cloudinary": false
    }

GenerationRequest fields:

| Field | Type | Required | Default | Validation / meaning |
| --- | --- | --- | --- | --- |
| topic | string | Yes | — | At least 3 characters |
| max_revisions | integer | No | 2 | Range 1–5 |
| max_searches | integer | No | 3 | Range 1–10 |
| llm_provider | string or null | No | null | google, openai, or nvidia; null uses settings |
| llm_model | string or null | No | null | Model override; null uses configured model |
| tts_provider | string or null | No | null | Schema permits google, elevenlabs, nvidia, or edge; null uses settings |
| audio_format | string | No | mp3 | mp3 or wav |
| upload_cloudinary | boolean | No | true | Try Cloudinary upload when enabled |

The TTS request schema accepts nvidia, but the current TTS factory implements only google, elevenlabs, and edge. A request using nvidia passes Pydantic validation and then fails while selecting the TTS provider.

Successful response shape:

    {
      "thread_id": "generated-session-id",
      "topic": "How biomimicry changes underwater robot propulsion",
      "outline": "Generated outline text",
      "script": "Generated two-host script",
      "dialogue_lines": ["First spoken line", "Second spoken line"],
      "audio_url": null,
      "local_audio_path": "output/podcast_ab12cd34.mp3",
      "audio_format": "mp3",
      "revisions_completed": 2,
      "status": "completed"
    }

audio_url is null if upload is disabled, Cloudinary credentials are missing, or upload fails. The local audio file is retained. Invalid request bodies normally receive FastAPI's 422 validation response. Generation exceptions are caught by the route and returned as HTTP 500.

## CLI

Run commands from backend/:

    uv run python cli.py generate --topic "CRISPR gene editing in agriculture"
    uv run python cli.py generate --topic "CRISPR gene editing in agriculture" --llm-provider openai --llm-model gpt-4o --tts-provider elevenlabs --audio-format wav --no-upload
    uv run python cli.py check-config

The generate command supports:

| Option | Meaning |
| --- | --- |
| --topic, -t | Required podcast topic |
| --llm-provider, -l | google, openai, or nvidia |
| --llm-model, -m | Model name override |
| --tts-provider | google, elevenlabs, or edge in the implemented factory |
| --audio-format, -f | mp3 or wav |
| --max-revisions, -r | Revision-loop limit; default 2 |
| --max-searches, -s | Research-loop limit; default 3 |
| --upload / --no-upload | Enable or disable Cloudinary upload; default enabled |
| --verbose, -v | Enable debug logging |

check-config prints configured provider and storage readiness. It does not validate every provider by making a live generation request.

## Streamlit UI

The UI entry point is app.py at repository root. The app code currently computes its backend import directory one parent above the repository; that path should be corrected if the UI cannot import backend modules. The backend/README quickstart from older docs is not authoritative for the current folder layout.

## Python entry points

There is no separate podcast_agent SDK package in the current backend layout. From a process whose import path includes backend/, the controller functions are:

    from controllers.podcast_controller import (
        generate_podcast,
        generate_podcast_async,
        get_system_status,
    )
    from schemas.podcast import GenerationRequest

generate_podcast accepts GenerationRequest, optional thread_id, and optional on_node_callback. generate_podcast_async exposes the async equivalent. Both return GenerationResponse.

