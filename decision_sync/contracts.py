"""Shared, serializable records used by the decision-sync workflow.

Keep policy inputs explicit: catalog metadata describes likely coverage, while
observations (which contain facts) become visible only after an artifact is
transferred and verified.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any


def utc_datetime(value: str | datetime) -> datetime:
    """Parse a timestamp and normalize it to aware UTC."""
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00")) if isinstance(value, str) else value
    if parsed.tzinfo is None:
        raise ValueError("timestamps must include a timezone")
    return parsed.astimezone(timezone.utc)


def timestamp(value: datetime) -> str:
    return utc_datetime(value).isoformat().replace("+00:00", "Z")


@dataclass(frozen=True)
class Requirement:
    requirement_id: str
    predicate: str
    entity_id: str
    location: str
    allowed_source_classes: tuple[str, ...] = ()
    valid_for_seconds: int | None = None
    context: dict[str, str] = field(default_factory=dict)
    answer_label: str | None = None


@dataclass(frozen=True)
class Question:
    question_id: str
    incident_id: str
    text: str
    submitted_at: str
    requirements: tuple[Requirement, ...]
    rule: str = "all_requirements_satisfied"
    valid_until: str | None = None
    scope: dict[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        utc_datetime(self.submitted_at)
        if self.valid_until:
            utc_datetime(self.valid_until)
        if not self.requirements:
            raise ValueError("a question must declare at least one requirement")
        if self.rule not in {"all_requirements_satisfied", "any_blocking_fact"}:
            raise ValueError(f"unsupported decision rule: {self.rule}")


@dataclass(frozen=True)
class CatalogEntry:
    artifact_id: str
    source_id: str
    version_id: str
    incident_id: str
    available_at: str
    source_class: str
    size_bytes: int
    sha256: str
    coverage: tuple[tuple[str, str, str], ...] = ()

    def __post_init__(self) -> None:
        utc_datetime(self.available_at)
        if self.size_bytes < 0:
            raise ValueError("size_bytes cannot be negative")


@dataclass(frozen=True)
class Observation:
    artifact_id: str
    version_id: str
    incident_id: str
    requirement_id: str
    predicate: str
    entity_id: str
    location: str
    value: str
    observed_at: str
    source_class: str
    source_locator: str
    context: dict[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        utc_datetime(self.observed_at)


@dataclass(frozen=True)
class RequirementResult:
    requirement_id: str
    reason: str
    observation: Observation | None = None


@dataclass(frozen=True)
class DecisionResult:
    question_id: str
    status: str
    answer: str
    as_of: str
    requirements: tuple[RequirementResult, ...]
    citations: tuple[dict[str, str], ...] = ()
    revision: int = 0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class ReplayEvent:
    at: str
    event_type: str
    incident_id: str
    policy: str
    question_id: str | None = None
    artifact_id: str | None = None
    bytes_delta: int = 0
    details: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        utc_datetime(self.at)

