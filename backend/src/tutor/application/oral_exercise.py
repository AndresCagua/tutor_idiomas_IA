"""Prompts y parsing del ejercicio oral guiado."""

import json
import re

from tutor.domain.entities import OralExercise


def exercise_prompt(objective: str, goal: str, level: str) -> str:
    return (
        "You are an English speaking tutor. The learner wants guided speaking practice. "
        "Create one short paragraph in English (60-90 words) related to the learner objective. "
        "Return valid JSON with string keys objective, expected_text, and next_step. "
        "The next_step must ask the learner to read expected_text aloud. "
        f"Practice goal: {goal}. Level: {level}. Learner objective: {objective}"
    )


def parse_exercise(raw: str) -> OralExercise:
    try:
        data = json.loads(_extract_json(raw))
        objective = data["objective"]
        expected_text = data["expected_text"]
        next_step = data["next_step"]
    except (json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
        raise RuntimeError("Gemini devolvió un ejercicio oral inválido.") from exc
    values = (objective, expected_text, next_step)
    if not all(isinstance(value, str) and value.strip() for value in values):
        raise RuntimeError("Gemini devolvió un ejercicio oral inválido.")
    return OralExercise(
        objective=objective.strip(),
        expected_text=expected_text.strip(),
        next_step=next_step.strip(),
    )


def _extract_json(raw: str) -> str:
    cleaned = raw.strip()
    fenced = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", cleaned, flags=re.DOTALL | re.IGNORECASE)
    if fenced is not None:
        return fenced.group(1).strip()
    return cleaned
