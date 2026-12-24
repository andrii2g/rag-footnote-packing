"""Inputs shared by the two packing strategies."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Paragraph:
    id: str
    text: str
    refs: tuple[str, ...]


@dataclass(frozen=True)
class Manual:
    paragraphs: dict[str, Paragraph]
    notes: dict[str, str]


@dataclass(frozen=True)
class Question:
    id: str
    question: str
    ranking: tuple[str, ...]
    expected_answer: str
