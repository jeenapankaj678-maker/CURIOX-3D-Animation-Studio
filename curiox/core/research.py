"""Shared research brief module (Phase 1 scaffold)."""

from __future__ import annotations

from .models import ResearchBrief


def build_brief(topic: str, language: str = "hi", key_points: list[str] | None = None, sources: list[str] | None = None) -> ResearchBrief:
    """Create a structured research brief consumable by script generation modules."""
    if not topic.strip():
        raise ValueError("Research topic must not be empty.")
    return ResearchBrief(
        topic=topic.strip(),
        language=language,
        key_points=[p.strip() for p in (key_points or []) if p.strip()],
        sources=[s.strip() for s in (sources or []) if s.strip()],
    )
