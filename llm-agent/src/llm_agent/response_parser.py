import json
import re
from typing import Any


def extract_json_from_text(text: str) -> dict[str, Any]:
    """
    Extract JSON from text. Try multiple strategies:
    1. Direct json.loads
    2. Extract from ```json...``` block
    3. Find JSON in curly braces
    4. Fallback to raw_text
    """
    text = text.strip()

    # Strategy 1: Direct JSON
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # Strategy 2: Extract from ```json...``` block
    match = re.search(r"```(?:json)?\s*\n?({.*?})\s*\n?```", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            pass

    # Strategy 3: Find first JSON object in curly braces
    # This is fragile but helps in edge cases
    match = re.search(r"({.*?})\s*$", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            pass

    # Fallback: wrap raw text
    return {"raw_text": text}


def parse_schedule_response(raw_response: str) -> dict[str, Any]:
    """Parse schedule feedback response."""
    data = extract_json_from_text(raw_response)
    # Ensure required fields exist, fallback if missing
    return {
        "summary": data.get("summary", ""),
        "suggestions": data.get("suggestions", []),
    }


def parse_session_response(raw_response: str) -> dict[str, Any]:
    """Parse session feedback response."""
    data = extract_json_from_text(raw_response)
    return {
        "summary": data.get("summary", ""),
        "analysis": data.get("analysis", ""),
        "advice": data.get("advice", ""),
    }


def parse_daily_response(raw_response: str) -> dict[str, Any]:
    """Parse daily feedback response."""
    data = extract_json_from_text(raw_response)
    return {
        "execution_summary": data.get("execution_summary", ""),
        "pattern_analysis": data.get("pattern_analysis", ""),
        "tomorrow_suggestion": data.get("tomorrow_suggestion", ""),
    }


def parse_response(feedback_type: str, raw_response: str) -> dict[str, Any]:
    """Route to appropriate parser based on feedback type."""
    if feedback_type == "schedule":
        return parse_schedule_response(raw_response)
    elif feedback_type == "session":
        return parse_session_response(raw_response)
    elif feedback_type == "daily":
        return parse_daily_response(raw_response)
    else:
        raise ValueError(f"Unknown feedback_type: {feedback_type}")
