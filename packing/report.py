"""Prepare the offline report using the same Python rules at every budget."""

import json
from dataclasses import asdict
from itertools import count
from pathlib import Path

from .answers import INSUFFICIENT, answer
from .models import Manual, Question
from .packer import pack, word_count

DEFAULT_BUDGET = 18
TEMPLATES = Path(__file__).resolve().parents[1] / "templates"


def _runs(manual: Manual, question: Question, *, with_notes: bool) -> list[dict]:
    """Index results by budget. Once everything fits, larger budgets reuse the last run."""
    runs = []
    for budget in count():
        result = pack(manual, question.ranking, budget, with_notes=with_notes)
        response = answer(question.id, result.context)
        status = "match" if response == question.expected_answer else "mismatch"
        if response == INSUFFICIENT:
            status = "missing"

        runs.append({
            "used": result.used,
            "answer": response,
            "status": status,
            "steps": [
                {
                    "id": step.paragraph_id,
                    "notes": step.new_notes,
                    "cost": step.cost,
                    "reason": step.reason,
                }
                for step in result.decisions
            ],
        })
        if all(step.accepted for step in result.decisions):
            break
    return runs


def build_data(manual: Manual, questions: list[Question], budget: int = DEFAULT_BUDGET) -> dict:
    if budget < 0:
        raise ValueError("Word budget must be non-negative")
    return {
        "budget": budget,
        "default": DEFAULT_BUDGET,
        "paragraphs": {
            pid: {"text": p.text, "refs": p.refs, "words": word_count(p.text)}
            for pid, p in manual.paragraphs.items()
        },
        "notes": {
            ref: {"text": text, "words": word_count(text)}
            for ref, text in manual.notes.items()
        },
        "questions": [
            {
                **asdict(question),
                "plain": _runs(manual, question, with_notes=False),
                "grouped": _runs(manual, question, with_notes=True),
            }
            for question in questions
        ],
    }


def render_report(
    manual: Manual, questions: list[Question], budget: int = DEFAULT_BUDGET
) -> str:
    """Return one self-contained document. Keep fixture text inside the JSON element."""
    data = build_data(manual, questions, budget)
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    template = (TEMPLATES / "report.html").read_text(encoding="utf-8")
    style = (TEMPLATES / "report.css").read_text(encoding="utf-8")
    script = (TEMPLATES / "report.js").read_text(encoding="utf-8")
    return (
        template.replace("{{STYLE}}", style)
        .replace("{{SCRIPT}}", script)
        .replace("{{DATA}}", payload)
    )
