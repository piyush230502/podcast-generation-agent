"""Streamlit UI for AI Podcast Generation Agent.

Sends all requests to the FastAPI backend over HTTP.
Note: Temporary frontend. Future migration planned to React.js + Vite + Tailwind CSS.
"""

import json
import os
from pathlib import Path
from urllib import error, request as urlrequest

import streamlit as st

API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000").rstrip("/")


# Calls the FastAPI status endpoint to check which providers and storage are ready
def fetch_system_status() -> dict | None:
    try:
        with urlrequest.urlopen(f"{API_BASE_URL}/api/v1/podcast/status", timeout=5) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None


# Sends the podcast request to FastAPI and returns the generated episode JSON
def request_podcast_generation(payload: dict) -> dict:
    body = json.dumps(payload).encode("utf-8")
    req = urlrequest.Request(
        url=f"{API_BASE_URL}/api/v1/podcast/generate",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlrequest.urlopen(req, timeout=600) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Backend returned HTTP {exc.code}: {detail}") from exc
    except error.URLError as exc:
        raise RuntimeError(f"Could not reach FastAPI backend at {API_BASE_URL}: {exc.reason}") from exc


st.set_page_config(
    page_title="AI Podcast Generation Studio",
    page_icon="🎙️",
    layout="wide",
)

st.title("🎙️ AI Podcast Generation Studio")
st.caption("Autonomous multi-host research, scriptwriting, speech synthesis & CDN delivery powered by LangGraph.")

system_status = fetch_system_status()
providers = (system_status or {}).get("providers", {})
storage = (system_status or {}).get("storage", {})
backend_reachable = system_status is not None

# -------------------------------------------------------------
# Sidebar Configuration
# -------------------------------------------------------------
with st.sidebar:
    st.header("⚙️ Agent & Audio Settings")

    st.subheader("Language Model (LLM)")
    llm_provider = st.selectbox(
        "LLM Provider",
        options=["google", "openai", "nvidia"],
        index=0,
        help="Select the LLM provider for outline, research planning, and dialogue writing.",
    )

    default_models = {
        "google": "gemini-2.5-flash",
        "openai": "gpt-4o",
        "nvidia": "meta/llama-3.1-70b-instruct",
    }
    llm_model = st.text_input("Model Name", value=default_models[llm_provider])

    st.divider()

    st.subheader("Text-to-Speech (TTS)")
    tts_provider = st.selectbox(
        "TTS Provider",
        options=["edge", "google", "elevenlabs"],
        index=0,
        help="Edge-TTS is free & local. Google Chirp 3 HD requires GCP credentials. ElevenLabs requires API key.",
    )

    audio_format = st.radio(
        "Audio Format",
        options=["mp3", "wav"],
        index=0,
        horizontal=True,
    )

    st.divider()

    st.subheader("Workflow Parameters")
    max_revisions = st.slider("Max Revisions (Critique Loop)", min_value=1, max_value=4, value=2)
    max_searches = st.slider("Max Searches per Loop", min_value=1, max_value=5, value=2)

    upload_cloudinary = st.checkbox(
        "Upload to Cloudinary (CDN URL)",
        value=bool(storage.get("cloudinary_configured", False)),
        help="Uploads the final audio to Cloudinary CDN and provides direct download link.",
    )

    st.divider()
    st.subheader("API Status")
    if not backend_reachable:
        st.warning(f"Backend API unreachable at `{API_BASE_URL}`.")
    else:
        col1, col2 = st.columns(2)
        with col1:
            st.write("Gemini:", "✅" if providers.get("google_llm_ready") else "⚠️")
            st.write("OpenAI:", "✅" if providers.get("openai_llm_ready") else "⚠️")
            st.write("NVIDIA:", "✅" if providers.get("nvidia_llm_ready") else "⚠️")
        with col2:
            st.write("Cloudinary:", "✅" if storage.get("cloudinary_configured") else "⚠️")
            st.write("Edge-TTS:", "✅ Ready" if providers.get("edge_tts_ready") else "⚠️")
            st.write("MongoDB:", "✅" if storage.get("mongodb_configured") else "💾 Memory")


# -------------------------------------------------------------
# Main Application Content
# -------------------------------------------------------------
default_topic = "Explore the use of bio-inspired fluid dynamics in the design of underwater robots and vehicles"
topic = st.text_area(
    "Enter Podcast Topic or Research Question:",
    value=default_topic,
    height=100,
    help="Be as specific or broad as you want. The agent will autonomously gather research and cite academic papers.",
)

col_run, col_clear = st.columns([1, 5])
with col_run:
    start_btn = st.button("🚀 Generate Podcast", type="primary", use_container_width=True)

if start_btn:
    if not topic.strip():
        st.error("Please enter a valid podcast topic.")
    else:
        status_box = st.status("Sending request to FastAPI backend...", expanded=True)

        payload = {
            "topic": topic.strip(),
            "max_revisions": max_revisions,
            "max_searches": max_searches,
            "llm_provider": llm_provider,
            "llm_model": llm_model,
            "tts_provider": tts_provider,
            "audio_format": audio_format,
            "upload_cloudinary": upload_cloudinary,
        }

        try:
            status_box.update(label="Agent researching, drafting, and synthesizing speech...", state="running")
            response = request_podcast_generation(payload)
            status_box.update(label="Podcast generation completed successfully! 🎉", state="complete", expanded=False)

            st.success("Podcast Episode Successfully Created!")

            # -------------------------------------------------------------
            # Audio Player & CDN Delivery
            # -------------------------------------------------------------
            st.subheader("🎧 Listen to Episode")
            local_audio_path = response.get("local_audio_path")
            audio_fmt = response.get("audio_format", "mp3")
            audio_bytes = None
            if local_audio_path and Path(local_audio_path).exists():
                audio_bytes = Path(local_audio_path).read_bytes()
                mime_type = "audio/wav" if audio_fmt.lower() == "wav" else "audio/mpeg"
                st.audio(audio_bytes, format=mime_type)

            audio_url = response.get("audio_url")
            if audio_url:
                st.info(f"🌐 **Cloudinary CDN URL:** [{audio_url}]({audio_url})")
                if audio_bytes is not None:
                    st.download_button(
                        label="⬇️ Download Audio (Direct)",
                        data=audio_bytes,
                        file_name=f"podcast.{audio_fmt}",
                        mime="audio/wav" if audio_fmt.lower() == "wav" else "audio/mpeg",
                    )

            # -------------------------------------------------------------
            # Tabs for Script, Outline, Details
            # -------------------------------------------------------------
            tab_script, tab_outline, tab_details = st.tabs(["📝 Dialogue Script", "📑 Outline & Research", "🔍 Metadata"])

            with tab_script:
                dialogue_lines = response.get("dialogue_lines", [])
                st.write(f"**Total Dialogue Lines:** {len(dialogue_lines)}")
                for idx, line in enumerate(dialogue_lines):
                    is_host1 = (idx % 2 == 0)
                    speaker_name = "Host 1 (Alex)" if is_host1 else "Host 2 (Sam)"
                    bg_color = "#f0f7ff" if is_host1 else "#fbf0ff"
                    border_color = "#3b82f6" if is_host1 else "#a855f7"

                    st.markdown(
                        f"""
                        <div style="background-color: {bg_color}; border-left: 4px solid {border_color}; padding: 10px 15px; border-radius: 6px; margin-bottom: 8px;">
                            <strong style="color: {border_color};">{speaker_name}:</strong> {line}
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

            with tab_outline:
                st.subheader("Generated Outline")
                st.markdown(response.get("outline", ""))

            with tab_details:
                st.json({
                    "thread_id": response.get("thread_id"),
                    "topic": response.get("topic"),
                    "revisions_completed": response.get("revisions_completed"),
                    "audio_format": audio_fmt,
                    "audio_url": audio_url,
                    "local_audio_path": local_audio_path,
                })

        except Exception as exc:
            status_box.update(label="Podcast generation failed", state="error")
            st.error(f"Error during generation: {exc}")
