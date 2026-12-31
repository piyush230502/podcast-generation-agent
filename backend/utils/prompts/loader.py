"""Prompt Loader: loads markdown prompt templates into LangChain ChatPromptTemplates."""

from pathlib import Path
from langchain_core.prompts import ChatPromptTemplate

TEMPLATES_DIR = Path(__file__).parent / "templates"


# Reads and returns the text of a prompt template markdown file
def load_raw_template(template_name: str) -> str:
    """Load the raw text content of a markdown prompt file."""
    if not template_name.endswith(".md"):
        template_name = f"{template_name}.md"
    template_path = TEMPLATES_DIR / template_name
    if not template_path.exists():
        raise FileNotFoundError(f"Prompt template not found at {template_path}")
    return template_path.read_text(encoding="utf-8").strip()


# Builds the prompt used to generate the podcast outline
def get_outline_prompt() -> ChatPromptTemplate:
    """ChatPromptTemplate for podcast outline."""
    system_text = load_raw_template("podcast_outline.md")
    return ChatPromptTemplate.from_messages([
        ("system", system_text),
        ("human", "{task}"),
    ])


# Builds the prompt used to create a research search query
def get_research_plan_prompt() -> ChatPromptTemplate:
    """ChatPromptTemplate for research query generation."""
    system_text = load_raw_template("research_plan.md")
    return ChatPromptTemplate.from_messages([
        ("system", system_text),
        ("human", "{task}"),
    ])


# Builds the prompt used by the research agent when calling search tools
def get_research_task_prompt() -> ChatPromptTemplate:
    """ChatPromptTemplate for tool calling agent."""
    system_text = load_raw_template("research_task.md")
    return ChatPromptTemplate.from_messages([
        ("system", system_text),
        ("human", "{query}"),
    ])


# Builds the prompt used to write or revise the podcast script
def get_writer_prompt() -> ChatPromptTemplate:
    """ChatPromptTemplate for podcast script writer."""
    system_text = load_raw_template("writer.md")
    return ChatPromptTemplate.from_messages([
        ("system", system_text),
        ("human", "{task}\n\nHere is my outline:\n\n{outline}"),
    ])


# Builds the prompt used to review and critique the draft script
def get_critique_prompt() -> ChatPromptTemplate:
    """ChatPromptTemplate for podcast critique."""
    system_text = load_raw_template("critique.md")
    return ChatPromptTemplate.from_messages([
        ("system", system_text),
        ("human", "{draft}"),
    ])


# Builds the prompt used to turn critique feedback into a new search query
def get_research_critique_prompt() -> ChatPromptTemplate:
    """ChatPromptTemplate for critique-guided research."""
    system_text = load_raw_template("research_critique.md")
    return ChatPromptTemplate.from_messages([
        ("system", system_text),
        ("human", "{critique}"),
    ])
