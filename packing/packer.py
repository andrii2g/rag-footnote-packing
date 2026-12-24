"""Greedy context packing in retrieval order, with an audit trail."""

from collections.abc import Sequence
from dataclasses import dataclass

from .models import Manual


@dataclass(frozen=True)
class Context:
    """Only the admitted evidence is visible to the answer function."""

    paragraphs: dict[str, str]
    notes: dict[str, str]


@dataclass(frozen=True)
class Decision:
    paragraph_id: str
    new_notes: tuple[str, ...]
    cost: int
    remaining: int  # Before considering this candidate.

    @property
    def accepted(self) -> bool:
        return self.cost <= self.remaining

    @property
    def reason(self) -> str:
        if self.accepted:
            return ""
        unit = "word" if self.cost == 1 else "words"
        return f"Needs {self.cost} {unit}, {self.remaining} available"


@dataclass(frozen=True)
class PackingResult:
    context: Context
    used: int
    decisions: tuple[Decision, ...]


def word_count(text: str) -> int:
    return len(text.split())


def pack(
    manual: Manual, ranking: Sequence[str], budget: int, *, with_notes: bool
) -> PackingResult:
    """Pack a validated ranking. Charge a shared note only on its first admission."""
    if budget < 0:
        raise ValueError("Word budget must be non-negative")

    paragraphs = {}
    notes = {}
    decisions = []
    remaining = budget
    for pid in ranking:
        paragraph = manual.paragraphs[pid]
        refs = paragraph.refs if with_notes else ()
        new_notes = tuple(ref for ref in refs if ref not in notes)
        cost = word_count(paragraph.text) + sum(
            word_count(manual.notes[ref]) for ref in new_notes
        )
        decision = Decision(pid, new_notes, cost, remaining)
        decisions.append(decision)
        if not decision.accepted:
            continue

        paragraphs[pid] = paragraph.text
        for ref in new_notes:
            notes[ref] = manual.notes[ref]
        remaining -= cost

    return PackingResult(Context(paragraphs, notes), budget - remaining, tuple(decisions))
