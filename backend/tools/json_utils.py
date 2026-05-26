"""Robust JSON extraction from LLM output that may be truncated or wrapped in markdown."""
import json
import re
from typing import Any


def extract_json(text: str) -> Any:
    """
    Try to parse JSON from LLM output, handling:
    - Markdown code fences (```json ... ```)
    - Leading/trailing whitespace or prose
    - Truncated JSON (attempts to auto-close)
    """
    text = text.strip()

    # Strip markdown code fences
    if "```" in text:
        blocks = re.findall(r"```(?:json)?\s*([\s\S]*?)```", text)
        if blocks:
            text = blocks[0].strip()

    # Direct parse attempt
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # Find outermost { ... } or [ ... ]
    for start_char, end_char in [('{', '}'), ('[', ']')]:
        start = text.find(start_char)
        if start == -1:
            continue
        # Try the full span first
        end = text.rfind(end_char)
        if end > start:
            try:
                return json.loads(text[start:end + 1])
            except json.JSONDecodeError:
                pass
        # Try to auto-close truncated JSON
        fragment = text[start:]
        closed = _auto_close(fragment, start_char, end_char)
        if closed:
            try:
                return json.loads(closed)
            except json.JSONDecodeError:
                pass

    raise ValueError(f"Could not extract valid JSON from LLM output: {text[:200]!r}")


def _auto_close(fragment: str, open_char: str, close_char: str) -> str:
    """Attempt to close an unterminated JSON object/array by counting brackets."""
    depth = 0
    in_string = False
    escape = False
    for i, ch in enumerate(fragment):
        if escape:
            escape = False
            continue
        if ch == '\\' and in_string:
            escape = True
            continue
        if ch == '"':
            in_string = not in_string
            continue
        if in_string:
            continue
        if ch == open_char:
            depth += 1
        elif ch == close_char:
            depth -= 1
            if depth == 0:
                return fragment[:i + 1]

    if depth > 0:
        # Truncated — close all open structures
        # End the current string if open
        suffix = ""
        if in_string:
            suffix += '"'
        suffix += close_char * depth
        return fragment + suffix

    return fragment
