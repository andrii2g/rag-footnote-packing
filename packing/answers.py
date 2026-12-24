"""Small extraction rules for the three fictional manual questions."""

from collections.abc import Iterable

from .packer import Context

INSUFFICIENT = "Insufficient evidence"


def _after(texts: Iterable[str], prefix: str) -> str:
    for text in texts:
        if text.startswith(prefix):
            return text[len(prefix):].removesuffix(".").strip()
    return ""


def answer(question_id: str, context: Context) -> str:
    """Read only admitted text. The ranking and expected answer are unavailable."""
    paragraphs = context.paragraphs.values()
    if question_id == "Q1":
        duration = _after(paragraphs, "Members can borrow a camera for ")
        if duration:
            exception = _after(context.notes.values(), "Weekend loans must be returned on ")
            return exception or duration.capitalize()
    elif question_id == "Q2":
        camera = _after(paragraphs, "Camera kits must include ")
        tripod = _after(paragraphs, "Tripod kits must include ")
        if camera and tripod:
            return f"{camera.capitalize()} and {tripod}"
    elif question_id == "Q3":
        location = _after(paragraphs, "The indoor return box is ")
        if location:
            return location.capitalize()
    else:
        raise ValueError(f"No answer rule for question {question_id!r}")
    return INSUFFICIENT
