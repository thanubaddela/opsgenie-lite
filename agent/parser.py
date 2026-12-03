"""JSON output parser with fallback (task 2.6)."""
import json
import re
from pydantic import ValidationError
from .schema import Diagnosis


def _extract_json(text: str):
    text = re.sub(r"```(?:json)?", "", text or "").strip()
    start = text.find("{")
    while start != -1:           # find the first balanced {...} that parses
        depth = 0
        for i in range(start, len(text)):
            depth += (text[i] == "{") - (text[i] == "}")
            if depth == 0:
                try:
                    return json.loads(text[start:i + 1])
                except json.JSONDecodeError:
                    break
        start = text.find("{", start + 1)
    return None


def parse_diagnosis(text: str) -> dict:
    """Always returns a dict with the 4 keys plus 'parse_ok'."""
    data = _extract_json(text)
    if data is not None:
        try:
            if isinstance(data.get("confidence"), str):
                data["confidence"] = float(data["confidence"].strip("% ")) / (
                    100 if "%" in data["confidence"] else 1)
            if isinstance(data.get("evidence"), str):
                data["evidence"] = [data["evidence"]]
            d = Diagnosis(**data).model_dump()
            d["parse_ok"] = True
            return d
        except (ValidationError, ValueError, TypeError):
            pass
    return {  # fallback: never crash the API
        "root_cause": "unknown", "confidence": 0.0,
        "evidence": [f"Model output could not be parsed: {(text or '')[:200]}"],
        "recommended_action": "Escalate to a human engineer for manual triage.",
        "parse_ok": False,
    }
