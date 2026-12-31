"""Dialogue parser: extracts clean alternating dialogue lines from raw script draft."""

import logging
import re

from schemas.podcast import PodcastDialogueLine

logger = logging.getLogger(__name__)


# Splits the raw script into clean spoken lines and removes labels and stage notes
def parse_podcast_script(raw_script: str) -> list[str]:
    """Parse raw script into a list of clean dialogue lines alternating between two hosts.
    
    Filters out empty lines, sound effect annotations [brackets], and markdown stage directions.
    """
    lines = []
    for line in raw_script.splitlines():
        cleaned = line.strip()
        if not cleaned:
            continue

        # Strip speaker labels with arbitrary markdown formatting (e.g. *Speaker 1:*, Host 1:, **Host A:**, *Host 1*:)
        cleaned = re.sub(
            r"^\*+\s*(?:Host|Speaker)\s*[0-9A-Za-z]+\s*[:*]+\s*",
            "",
            cleaned,
            flags=re.IGNORECASE,
        ).strip()
        cleaned = re.sub(
            r"^(?:Host|Speaker)\s*[0-9A-Za-z]+\s*[:*]+\s*",
            "",
            cleaned,
            flags=re.IGNORECASE,
        ).strip()

        # Remove surrounding markdown markers
        cleaned = re.sub(r"^\*+|\*+$", "", cleaned).strip()

        # Skip pure stage directions or headers
        if (cleaned.startswith("[") and cleaned.endswith("]")) or (cleaned.startswith("(") and cleaned.endswith(")")):
            continue
        if cleaned.startswith("#"):
            continue

        if cleaned:
            lines.append(cleaned)

    logger.info("Parsed %d dialogue line(s) from script.", len(lines))
    return lines


# Assigns each script line to Host 1 or Host 2 in alternating order
def to_dialogue_objects(parsed_lines: list[str]) -> list[PodcastDialogueLine]:
    """Convert parsed text lines into structured PodcastDialogueLine models with assigned speaker."""
    dialogue_objs = []
    for idx, text in enumerate(parsed_lines):
        speaker = "Host 1" if idx % 2 == 0 else "Host 2"
        dialogue_objs.append(PodcastDialogueLine(speaker=speaker, text=text))
    return dialogue_objs
