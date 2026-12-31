# AI Podcast Generation Agent 🎙️

An enterprise-ready, modular, multi-provider autonomous podcast production platform built with **LangGraph**, supporting **Google Gemini**, **OpenAI**, and **NVIDIA NIM** LLMs, multi-provider TTS (**Microsoft Edge-TTS**, **Google Cloud Chirp 3 HD**, **ElevenLabs**), and **Cloudinary** CDN hosting.

---

## 📚 Documentation Index

Detailed documentation is available in the [`docs/`](docs/) directory and project root:

- 🏛️ **[System Architecture](docs/ARCHITECTURE.md)**: Layered design, component interactions, and multi-tenant concurrency model.
- 📖 **[API Reference & SDK](docs/api-reference.md)**: Full REST API documentation (endpoints, schemas, cURL examples), Python SDK methods, and CLI command reference.
- 🔄 **[LangGraph Workflow](docs/workflow.md)**: State machine topology, node lifecycle, research loops, critique cycles, and audio synthesis engine.
- 🛠️ **[Functionality & Debugging Guide](functionality.md)**: Deep dive into every file in the codebase and step-by-step troubleshooting runbook.
- 📋 **[Specification & Plan](SPECIFICATION.md)**: Original technical specifications, boundaries, and acceptance criteria.
- 📊 **[Status & Test Report](status.md)**: Implementation progress, bugs resolved, and latest verification logs.

---

## 🚀 Key Features

- **Autonomous Cyclic State Machine**: Faithful to the original research & critique LangGraph state machine — Research Loop (`podcast_outline` → `research_plan` → `research_agent`) and Revision Loop (`generate_script` → `perform_critique` → `research_critique`).
- **Decoupled Markdown Prompts**: All prompts live in separate Markdown files (`src/podcast_agent/prompts/templates/*.md`) and are dynamically compiled into LangChain `ChatPromptTemplate` instances.
- **Pluggable Multi-LLM Factory**: Switch effortlessly between **Google Gemini** (`gemini-2.5-flash`), **OpenAI** (`gpt-4o`), and **NVIDIA NIM** (`meta/llama-3.1-70b-instruct`) at runtime.
- **Pluggable Multi-TTS Engine**:
  - **Edge-TTS**: 100% free, local/offline capable, high-fidelity neural voices (`Christopher` & `Jenny`) requiring **zero API keys or cloud billing**.
  - **Google Cloud TTS**: Studio Chirp 3 HD voices (`Aoede` & `Puck`).
  - **ElevenLabs**: High-end voice cloning and streaming synthesis.
- **Parallel Audio Synthesis**: Concurrently synthesizes dialogue lines via `asyncio.gather()`, speeding up audio generation by up to 10x.
- **Natural Dialogue Stitching**: Seamlessly stitches audio with **200ms inter-dialogue silence padding** using `pydub`, with automatic FFmpeg discovery via `imageio-ffmpeg`.
- **Cloudinary CDN Hosting**: Automatically uploads the finished `.mp3` or `.wav` podcast to Cloudinary, providing a secure, public downloadable URL and auto-cleaning temporary local files.
- **Resilient Rate-Limiting & Retries**: Multi-layer fault tolerance with `tenacity` exponential backoff, LangGraph node `RetryPolicy(max_attempts=3)`, and `asyncio.Semaphore(5)` to prevent HTTP 429 throttling.
- **State Persistence**: Supports MongoDB state checkpointing (`MongoDBSaver` / `AsyncMongoDBSaver`) with automatic fallback to in-memory `MemorySaver`.
- **Triple Interface Support**:
  - 🖥️ **Streamlit Web Studio** (`frontend/app.py`): Interactive UI with live logs, audio player, and speech dialogue bubbles.
  - ⚡ **FastAPI REST Server** (`backend/main.py` & `backend/api/`): High-concurrency async endpoints with Swagger docs.
  - 💻 **Rich CLI** (`backend/cli.py`): Terminal tool with styled tables, progress spinners, and config diagnosis.

---

## 🛠️ Quickstart with `uv`

### 1. Install Dependencies
```bash
# Sync runtime and dev dependencies using uv
uv sync --extra dev
```

### 2. Configure Environment
Copy `.env.example` to `.env` and configure your credentials:
```bash
cp .env.example .env
```

| Provider / Feature | Environment Variables | Notes |
| :--- | :--- | :--- |
| **Google Gemini** | `GEMINI_API_KEY` or `GOOGLE_API_KEY` | Or `GOOGLE_CLOUD_PROJECT` for Vertex AI |
| **OpenAI** | `OPENAI_API_KEY` | For `gpt-4o`, `gpt-4o-mini` |
| **NVIDIA NIM** | `NVIDIA_API_KEY` | For Llama-3 / Nemotron |
| **Edge-TTS** | *None required* | **Free, works out-of-the-box** |
| **Google Cloud TTS** | `GOOGLE_APPLICATION_CREDENTIALS` | Path to GCP Service Account JSON |
| **ElevenLabs** | `ELEVENLABS_API_KEY` | For ElevenLabs neural voices |
| **Cloudinary** | `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET` | For direct CDN audio download URLs |
| **MongoDB** | `MONGODB_URI` | Optional; defaults to in-memory `MemorySaver` |

### 3. Check Configuration Status
```bash
cd backend
uv run python cli.py check-config
```

### 4. Run via Streamlit Web Studio (Frontend)
```bash
# From project root
uv run streamlit run frontend/app.py
```
Open your browser at `http://localhost:8501` to use the interactive dashboard.

### 5. Run via CLI
```bash
cd backend
# Default (Google Gemini + free Edge-TTS)
uv run python cli.py generate --topic "Bio-inspired fluid dynamics in underwater robotics"

# Custom providers and WAV format
uv run python cli.py generate \
  --topic "CRISPR gene editing in agriculture" \
  --llm-provider openai \
  --llm-model gpt-4o \
  --tts-provider elevenlabs \
  --audio-format wav
```

### 6. Run via FastAPI REST Backend
```bash
cd backend
uv run uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```
Interactive Swagger API documentation will be available at: `http://localhost:8000/docs`.

---

## 🧪 Testing Suite

The project includes unit, integration, and multi-user concurrency tests with 100% pass rates:

```bash
cd backend
# Run the entire test suite (17 tests)
uv run pytest tests/ -v

# Run only multi-user concurrency & state isolation tests
uv run pytest tests/test_concurrency.py -v

# Run with test coverage report
uv run pytest tests/ -v --cov=. --cov-report=term-missing
```

---

## 📁 Repository Structure

```text
podcast-generation-agent/
├── docs/                              # Comprehensive technical documentation
│   ├── ARCHITECTURE.md                # System architecture & concurrency model
│   ├── api-reference.md               # REST API & Python SDK reference
│   └── workflow.md                    # LangGraph state machine & audio lifecycle
├── frontend/                          # Web UI layer
│   └── app.py                         # Streamlit Web Studio
├── backend/                           # Layered FastAPI backend
│   ├── main.py                        # FastAPI entrypoint
│   ├── cli.py                         # Rich CLI interface
│   ├── .env / .env.example            # Environment configuration
│   ├── pyproject.toml / uv.lock       # uv package configuration
│   ├── api/                           # FastAPI routers & endpoint registration
│   ├── config/                        # Pydantic Settings & credentials
│   ├── controllers/                   # Feature logic, audio orchestration & LangGraph workflow
│   │   ├── podcast_controller.py
│   │   ├── audio_controller.py
│   │   └── graph/
│   ├── schemas/                       # Pydantic validation models & AgentState
│   ├── utils/                         # Feature helpers (llm, audio/tts, prompts, tools, storage)
│   └── tests/                         # Unit, integration & concurrency test suite
├── output/                            # Default audio output directory
└── requirements.txt                   # Pip requirements reference
```
