"""Unit tests for markdown prompt loader and ChatPromptTemplates."""

import pytest
from utils.prompts.loader import (
    load_raw_template,
    get_outline_prompt,
    get_research_plan_prompt,
    get_research_task_prompt,
    get_writer_prompt,
    get_critique_prompt,
    get_research_critique_prompt,
)


# Checks that every prompt markdown template file can be loaded and is not empty
def test_load_raw_templates():
    templates = [
        "podcast_outline.md",
        "research_plan.md",
        "research_task.md",
        "writer.md",
        "critique.md",
        "research_critique.md",
    ]
    for tmpl in templates:
        content = load_raw_template(tmpl)
        assert content is not None
        assert len(content) > 20


# Checks that the outline prompt fills in the topic correctly
def test_get_outline_prompt():
    prompt = get_outline_prompt()
    messages = prompt.format_messages(task="Autonomous submarines")
    assert len(messages) == 2
    assert messages[0].type == "system"
    assert messages[1].content == "Autonomous submarines"


# Checks that the writer prompt fills in topic, outline, research, and critique
def test_get_writer_prompt():
    prompt = get_writer_prompt()
    messages = prompt.format_messages(
        task="Fluid dynamics",
        outline="Intro and body",
        content="Research findings on shark skin",
        critique="Needs more depth",
    )
    assert len(messages) == 2
    assert "Fluid dynamics" in messages[1].content
