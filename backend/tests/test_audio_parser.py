"""Unit tests for script dialogue parsing."""

import pytest
from utils.audio.parser import parse_podcast_script, to_dialogue_objects


# Checks that the script parser removes speaker tags and stage directions cleanly
def test_parse_podcast_script():
    sample_script = """
    Welcome to Deep Sea Designs, where engineering meets the blue.
    [Sound of ocean waves fading]
    Host 1: Imagine a submarine moving with zero propeller noise.
    Host 2: That sounds impossible, but nature figured it out millions of years ago!
    
    *Speaker 1:* Exactly, shark denticles disrupt turbulent vortex shedding.
    Speaker 2: Which drops flow-induced drag significantly.
    Thanks for tuning in!
    """

    lines = parse_podcast_script(sample_script)
    assert len(lines) == 6
    assert lines[0] == "Welcome to Deep Sea Designs, where engineering meets the blue."
    assert lines[1] == "Imagine a submarine moving with zero propeller noise."
    assert lines[2] == "That sounds impossible, but nature figured it out millions of years ago!"
    assert lines[3] == "Exactly, shark denticles disrupt turbulent vortex shedding."
    assert "[Sound of ocean waves fading]" not in lines


# Checks that parsed lines are assigned to Host 1 and Host 2 in order
def test_to_dialogue_objects():
    lines = ["Line one", "Line two", "Line three"]
    objs = to_dialogue_objects(lines)
    assert len(objs) == 3
    assert objs[0].speaker == "Host 1"
    assert objs[1].speaker == "Host 2"
    assert objs[2].speaker == "Host 1"
