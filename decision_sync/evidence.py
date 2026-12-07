"""Deterministic evidence checks and answer rendering."""

from __future__ import annotations

from datetime import timedelta

from .contracts import (
    CatalogEntry,
    DecisionResult,
    Observation,
    Question,
    RequirementResult,
    timestamp,
    utc_datetime,
)


def evaluate_question(
    question: Question,
    observations: list[Observation],
    catalog: dict[str, CatalogEntry],
    as_of: str,
    revision: int = 0,
) -> DecisionResult:
    """Evaluate only applicable, available, fresh observations.

    Conflicting equally applicable values remain unresolved; no implicit
    source ranking or host-clock comparison is used.
    """
    now = utc_datetime(as_of)
    if question.valid_until and now > utc_datetime(question.valid_until):
        return DecisionResult(
            question.question_id, "expired", "Question expired before resolution.",
            timestamp(now), (), (), revision,
        )

    results: list[RequirementResult] = []
    for requirement in question.requirements:
        candidates = []
        stale_seen = False
        for observation in observations:
            artifact = catalog.get(observation.artifact_id)
            if artifact is None or artifact.version_id != observation.version_id:
                continue
            if utc_datetime(artifact.available_at) > now:
                continue
            if observation.incident_id != question.incident_id:
                continue
            if observation.requirement_id != requirement.requirement_id:
                continue
            if (observation.predicate != requirement.predicate
                    or observation.entity_id != requirement.entity_id
                    or observation.location != requirement.location):
                continue
            if requirement.allowed_source_classes and observation.source_class not in requirement.allowed_source_classes:
                continue
            if any(observation.context.get(key) != value for key, value in requirement.context.items()):
                continue
            if utc_datetime(observation.observed_at) > now:
                continue
            if requirement.valid_for_seconds is not None:
                age = now - utc_datetime(observation.observed_at)
                if age > timedelta(seconds=requirement.valid_for_seconds):
                    stale_seen = True
                    continue
            candidates.append(observation)

        # Latest observation time supersedes older records. Same-time
        # disagreement is a conflict unless the source data defines more.
        if candidates:
            latest_at = max(utc_datetime(o.observed_at) for o in candidates)
            latest = [o for o in candidates if utc_datetime(o.observed_at) == latest_at]
            values = {o.value for o in latest}
            if len(values) > 1:
                results.append(RequirementResult(requirement.requirement_id, "conflicting"))
                continue
            chosen = sorted(latest, key=lambda o: (o.artifact_id, o.source_locator))[0]
            results.append(RequirementResult(requirement.requirement_id, "satisfied", chosen))
        else:
            results.append(RequirementResult(requirement.requirement_id, "stale" if stale_seen else "missing"))

    satisfied = [r for r in results if r.reason == "satisfied"]
    requirement_by_id = {requirement.requirement_id: requirement for requirement in question.requirements}

    def render_visible_values(selected_results: list[RequirementResult]) -> str | None:
        labeled = []
        for result in selected_results:
            if not result.observation:
                continue
            label = requirement_by_id[result.requirement_id].answer_label
            if label:
                labeled.append(f"{label}: {result.observation.value}")
        return "; ".join(labeled) + "." if labeled else None

    blocked = [r for r in satisfied if r.observation and r.observation.value.lower() in {"closed", "blocked", "unsafe", "unavailable", "false"}]
    complete = len(satisfied) == len(question.requirements)

    if question.rule == "any_blocking_fact" and blocked:
        status = "answered"
        selected = blocked
        answer = render_visible_values(selected) or "A cited source reports a blocking condition as of the stated time."
    elif complete:
        status = "answered"
        selected = satisfied
        answer = render_visible_values(selected) or "All declared requirements have verified evidence as of the stated time."
    else:
        status = "pending"
        unmet = [r.requirement_id for r in results if r.reason != "satisfied"]
        answer = "Evidence is incomplete; unresolved requirements: " + ", ".join(unmet)
        selected = satisfied

    citations = tuple({
        "artifact_id": r.observation.artifact_id,
        "version_id": r.observation.version_id,
        "locator": r.observation.source_locator,
        "value": r.observation.value,
    } for r in selected if r.observation)
    return DecisionResult(question.question_id, status, answer, timestamp(now), tuple(results), citations, revision)

