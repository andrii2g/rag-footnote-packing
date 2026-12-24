"""Read the demo's small Markdown subset and fixed retrieval rankings."""

import json
import re

from .models import Manual, Paragraph, Question


_REFERENCE = re.compile(r"\[\^([a-zA-Z0-9_-]+)\]")
_DEFINITION = re.compile(_REFERENCE.pattern + r":\s*(.*)")


def parse_manual(text: str) -> Manual:
    """Number paragraphs in document order and resolve direct footnotes."""
    paragraphs = {}
    notes = {}
    lines = []

    def finish_paragraph() -> None:
        if not lines:
            return
        pid = f"P{len(paragraphs) + 1}"
        source = " ".join(lines)
        refs = tuple(dict.fromkeys(_REFERENCE.findall(source)))
        body = _REFERENCE.sub("", source)
        if "[^" in body:
            raise ValueError(f"{pid}: malformed footnote reference")
        if not body.strip():
            raise ValueError(f"{pid}: missing paragraph text")
        paragraphs[pid] = Paragraph(pid, " ".join(body.split()), refs)
        lines.clear()

    after_definition = False
    for number, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line:
            finish_paragraph()
            after_definition = False
        elif match := _DEFINITION.fullmatch(line):
            finish_paragraph()
            name, body = match.groups()
            if name in notes:
                raise ValueError(f"Line {number}: duplicate footnote [^{name}]")
            if not body or "[^" in body:
                raise ValueError(f"Line {number}: [^{name}] requires plain text")
            notes[name] = body
            after_definition = True
        elif after_definition:
            raise ValueError(f"Line {number}: expected a blank line after footnotes")
        else:
            lines.append(line)
    finish_paragraph()

    if not paragraphs:
        raise ValueError("Manual has no paragraphs")
    for paragraph in paragraphs.values():
        for ref in paragraph.refs:
            if ref not in notes:
                raise ValueError(f"{paragraph.id}: undefined footnote [^{ref}]")
    return Manual(paragraphs, notes)


def load_questions(text: str, manual: Manual) -> list[Question]:
    """Load a JSON array of questions, preserving each ranking's order."""
    rows = json.loads(text)
    if not isinstance(rows, list) or not rows:
        raise ValueError("Expected a non-empty array of questions")

    questions = []
    seen = set()
    for number, row in enumerate(rows, 1):
        if not isinstance(row, dict):
            raise ValueError(f"Question {number}: expected an object")
        for field in ("id", "question", "expected_answer"):
            value = row.get(field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"Question {number}: missing or invalid {field}")
        qid = row["id"]
        if not re.fullmatch(r"[a-zA-Z0-9_-]+", qid):
            raise ValueError(f"Question {number}: invalid id {qid!r}")
        if qid in seen:
            raise ValueError(f"Duplicate question id {qid!r}")
        seen.add(qid)

        ranking = row.get("ranking")
        if not isinstance(ranking, list) or not ranking:
            raise ValueError(f"{qid}: expected a non-empty ranking array")
        for pid in ranking:
            if not isinstance(pid, str) or pid not in manual.paragraphs:
                raise ValueError(f"{qid}: unknown paragraph {pid!r}")
        if len(set(ranking)) != len(ranking):
            raise ValueError(f"{qid}: duplicate paragraph in ranking")
        questions.append(Question(qid, row["question"], tuple(ranking), row["expected_answer"]))
    return questions
