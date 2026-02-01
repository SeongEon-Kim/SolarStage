"""LangGraph state definitions."""
from typing import TypedDict, Any


class SyllabusState(TypedDict, total=False):
    file_path: str
    document_id: str
    parsed_html: str
    parsed_markdown: str
    elements: list[dict]
    extract_data: dict
    evidence_list: list[dict]
    error: str | None


class ComparisonState(TypedDict, total=False):
    extract_a: dict
    extract_b: dict
    document_id_a: str
    document_id_b: str
    overview_comparison: list[dict]
    grading_comparison: list[dict]
    weekly_comparison: list[dict]
    summary: str
    grounded: bool | None
    context_text: str
    error: str | None


class DeadlineState(TypedDict, total=False):
    extracts: list[dict]
    document_ids: list[str]
    events: list[dict]
    weekly_loads: list[dict]
    peak_weeks: list[int]
    summary: str
    grounded: bool | None
    context_text: str
    error: str | None
