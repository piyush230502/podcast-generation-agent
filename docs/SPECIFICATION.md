# Project Specification and Current Implementation

## Purpose

This repository implements an AI podcast generation application. A request supplies a topic and optional workflow/provider settings. The application builds an outline, searches research sources, drafts and critiques a two-host script, synthesizes speech, and can upload the final audio to Cloudinary.

The current implementation is organized under backend/. This file describes the implemented layout and behavior; it is not a pending implementation plan.

## Interfaces

- Streamlit UI entry point: app.py at repository root.
- FastAPI application: backend/main.py.
- CLI: backend/cli.py.
- REST endpoints: POST /api/v1/podcast/generate, GET /api/v1/podcast/status, and GET /health.

The API request and response models are GenerationRequest and GenerationResponse in backend/schemas/podcast.py. See api-reference.md for payload details and CLI flags.

## Runtime components

| Concern | Current implementation |
| --- | --- |
| LLM providers | Google Gemini, OpenAI, NVIDIA NIM in backend/utils/llm/llm_factory.py |
| Graph | LangGraph StateGraph in backend/controllers/graph/ |
| Research | ArXiv, PubMed, Wikipedia tools in backend/utils/tools/ |
| Prompt templates | Markdown files in backend/utils/prompts/templates/ |
| TTS | Edge TTS, Google Cloud TTS, ElevenLabs in backend/utils/audio/tts/ |
| Audio parsing and export | backend/utils/audio/parser.py and stitcher.py |
| Persistence | MongoDB checkpointer with in-memory MemorySaver fallback |
| Audio hosting | Optional Cloudinary upload in backend/utils/storage/cloudinary_service.py |
| Settings | Pydantic Settings in backend/config/settings.py; loads backend/.env |

## Project layout

    app.py
    backend/
      main.py
      cli.py
      pyproject.toml
      uv.lock
      api/
        podcast_routes.py
      config/
        settings.py
      controllers/
        audio_controller.py
        podcast_controller.py
        graph/
          edges.py
          nodes.py
          workflow.py
      schemas/
        podcast.py
        state.py
      utils/
        audio/
          parser.py
          stitcher.py
          tts/
            base.py
            edge_tts_provider.py
            elevenlabs_tts.py
            factory.py
            google_tts.py
        llm/
          llm_factory.py
        prompts/
          loader.py
          templates/
            critique.md
            podcast_outline.md
            research_critique.md
            research_plan.md
            research_task.md
            writer.md
        storage/
          checkpointer.py
          cloudinary_service.py
        tools/
          arxiv_tool.py
          pubmed_tool.py
          rate_limiter.py
          wikipedia_tool.py
      tests/
    docs/
    output/
    pyproject.toml
    uv.lock

The root pyproject.toml and uv.lock describe a separate older src/podcast_agent package layout. Backend commands should use backend/pyproject.toml and backend/uv.lock.

## Configuration

Settings can be provided in backend/.env or through environment variables. Common variables include:

| Variable | Purpose |
| --- | --- |
| DEFAULT_LLM_PROVIDER, DEFAULT_LLM_MODEL | Default LLM selection |
| DEFAULT_TTS_PROVIDER, DEFAULT_AUDIO_FORMAT | Default speech provider and output format |
| GEMINI_API_KEY or GOOGLE_API_KEY | Google AI Studio |
| GOOGLE_CLOUD_PROJECT, GOOGLE_CLOUD_REGION | Vertex AI and Google Cloud configuration |
| OPENAI_API_KEY, OPENAI_MODEL | OpenAI |
| NVIDIA_API_KEY, NVIDIA_MODEL | NVIDIA NIM |
| GOOGLE_APPLICATION_CREDENTIALS | Google Cloud credentials |
| ELEVENLABS_API_KEY | ElevenLabs |
| CLOUDINARY_CLOUD_NAME, CLOUDINARY_API_KEY, CLOUDINARY_API_SECRET | Cloudinary uploads |
| MONGODB_URI, MONGODB_DB_NAME, MONGODB_COLLECTION_NAME | Graph checkpoints |
| OUTPUT_DIR | Generated audio location; defaults to output |

The complete settings list and defaults are in backend/config/settings.py. Edge TTS requires no provider key. MongoDB and Cloudinary are optional.

## Runtime commands

From the repository root, install the backend project dependencies and run an interface from backend/:

    cd backend
    uv sync
    uv run python cli.py check-config
    uv run python cli.py generate --topic "A topic for a research-backed podcast"
    uv run uvicorn main:app --reload --host 0.0.0.0 --port 8000

The Streamlit app entry point is app.py. Its current backend path setup is called out in status.md because it resolves one directory above the repository.

## Current constraints to track

- Request validation allows nvidia as a TTS provider, but the TTS factory currently supports only google, elevenlabs, and edge.
- The workflow graph builder uses get_checkpointer() for both sync and async graph construction, although the storage module also defines get_async_checkpointer().
- should_continue_tools uses a strict greater-than comparison, so max_searches=N results in N+1 research-agent rounds.
- The root package configuration still references the previous src/podcast_agent layout. The backend package has its own pyproject and lock file.

