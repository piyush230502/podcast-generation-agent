# System Architecture

This document describes the architecture present in the repository as it is currently laid out. The Python application lives in `backend/`; the Streamlit entry point is at the repository root in `app.py`.

## Runtime overview

```mermaid
flowchart TD
    User["User"] --> UI["Streamlit: app.py"]
    UI --> API["FastAPI: backend/main.py"]
    API --> AsyncController["podcast_controller.generate_podcast_async"]
    AsyncController --> Graph["LangGraph workflow"]
    Graph --> Research["ArXiv / PubMed / Wikipedia"]
    Graph --> Writer["Outline, research, script, critique"]
    AsyncController --> Audio["audio_controller"]
    Audio --> TTS["Edge / Google Cloud / ElevenLabs"]
    Audio --> Stitch["pydub stitcher"]
    Stitch --> Local["output/podcast_<id>.<format>"]
    Local --> Cloudinary["Optional Cloudinary upload"]
```

The user interacts only with the Streamlit UI (`app.py`), which sends requests to the FastAPI backend (`backend/main.py`). The FastAPI endpoint calls the asynchronous controller (`podcast_controller.generate_podcast_async`), which builds a LangGraph workflow, collects the final outline and draft, parses the script into dialogue lines, synthesizes audio via `audio_controller`, and returns a `GenerationResponse`.

## Layers and ownership

| Layer | Location | Responsibility |
| --- | --- | --- |
| User interface | `app.py` | Streamlit UI that calls the FastAPI backend over HTTP (`API_BASE_URL`, default `http://127.0.0.1:8000`) |
| HTTP API | `backend/main.py`, `backend/api/` | FastAPI entry point and thin route handlers (`/health`, `/api/v1/podcast/generate`, `/api/v1/podcast/status`) |
| Request coordination | `backend/controllers/podcast_controller.py` | Provides `get_system_status()` and `generate_podcast_async()` (creates a thread ID, builds the async graph, streams state updates, calls async audio generation, and returns `GenerationResponse`) |
| Audio orchestration | `backend/controllers/audio_controller.py` | Parses dialogue, selects TTS, synthesizes lines concurrently, stitches clips, and optionally uploads the final file |
| Graph orchestration | `backend/controllers/graph/` | Declares async LangGraph nodes, edges, and the async workflow builder |
| Schemas | `backend/schemas/` | Pydantic request/response models and the graph `AgentState` TypedDict |
| Provider and integration utilities | `backend/utils/` | LLM/TTS adapters, research tools, prompt loading, storage, retries, and audio processing |
| Prompt content | `backend/utils/prompts/templates/` | Markdown prompt templates consumed by graph nodes |

## Current repository layout

```text
podcast-generation-agent/
├── app.py                         # Streamlit UI entry point (HTTP client for FastAPI)
├── backend/
│   ├── main.py                    # FastAPI application entry point
│   ├── pyproject.toml             # Backend package and dependency configuration
│   ├── uv.lock                    # Backend dependency lock file
│   ├── api/
│   │   └── podcast_routes.py      # Generate and status routes
│   ├── config/
│   │   └── settings.py            # Pydantic Settings; reads backend/.env
│   ├── controllers/
│   │   ├── audio_controller.py    # Async audio orchestration
│   │   ├── podcast_controller.py  # Async podcast controller + system status
│   │   └── graph/
│   │       ├── edges.py
│   │       ├── nodes.py           # Async graph nodes
│   │       └── workflow.py        # Async StateGraph builder
│   ├── schemas/
│   │   ├── podcast.py
│   │   └── state.py
│   ├── utils/
│   │   ├── audio/
│   │   │   ├── parser.py
│   │   │   ├── stitcher.py
│   │   │   └── tts/
│   │   ├── llm/llm_factory.py
│   │   ├── prompts/
│   │   │   ├── loader.py
│   │   │   └── templates/
│   │   ├── storage/
│   │   └── tools/
│   └── tests/
├── docs/                          # Project documentation
├── output/                        # Generated audio and temporary clips
├── pyproject.toml                 # Root project metadata/configuration
└── uv.lock                        # Root lock file
```

`backend/pyproject.toml` is the configuration used for backend commands shown in this documentation. The root `pyproject.toml` and lock file also remain in the repository; they describe a separate older `src/podcast_agent` layout and should not be used as the source of backend module paths.

## Provider boundaries

- LLM selection is implemented by `backend/utils/llm/llm_factory.py`: Google Gemini, OpenAI, or NVIDIA NIM.
- TTS selection is implemented by `backend/utils/audio/tts/factory.py`: Edge TTS, Google Cloud TTS, or ElevenLabs.
- Research tools are registered in `backend/utils/tools/__init__.py`: ArXiv, PubMed, and Wikipedia.
- Cloudinary upload is optional at request time. The generated local audio file is kept even when an upload succeeds.
- The checkpointer utility has MongoDB and in-memory implementations. The current graph builder obtains its checkpointer through `get_checkpointer()`.

## Configuration and persistence

`backend/config/settings.py` reads `backend/.env` and environment variables. Defaults select Google for the LLM, Edge for TTS, and MP3 output. MongoDB is optional; the synchronous checkpointer factory falls back to `MemorySaver` when no URI is configured or MongoDB initialization fails. Cloudinary needs `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, and `CLOUDINARY_API_SECRET`.

## Implementation notes

- `GenerationRequest.tts_provider` currently accepts `nvidia`, but the TTS factory does not implement NVIDIA TTS. Selecting it passes request validation and then fails during provider selection.
- `backend/utils/storage/checkpointer.py` defines `get_async_checkpointer()`, but `build_podcast_graph()` currently calls `get_checkpointer()`.
- `app.py` communicates with FastAPI strictly over HTTP (`API_BASE_URL`, default `http://127.0.0.1:8000`) and has no direct imports from `backend/`. Start the FastAPI server before generating podcasts from Streamlit.
- `generate_podcast_async()` returns `local_audio_path` as a resolved absolute path so `app.py` can play local audio even when FastAPI runs from `backend/`.

