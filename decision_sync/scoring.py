"""Post-run scoring against evaluator-owned annotation records."""

from __future__ import annotations

from collections import Counter
from typing import Any


def _normalized(value: Any) -> str | None:
    if value is None:
        return None
    return " ".join(str(value).casefold().split())


def score_policy(policy_result: dict, annotations: dict) -> dict:
    """Score final policy decisions without exposing labels to selection."""
    question_results = policy_result.get("question_results", {})
    records = annotations.get("records", [])
    scored = []
    for record in records:
        question_id = record["question_id"]
        actual = question_results.get(question_id)
        expected_status = record["expected_status"]
        actual_status = actual.get("final_status") if actual else "unavailable"
        status_correct = actual_status == expected_status

        expected_value = record.get("expected_answer_value")
        requirement_rows = (actual or {}).get("requirements", [])
        actual_values = [item.get("evidence", {}).get("value")
                         for item in requirement_rows if item.get("evidence")]
        value_correct = (None if expected_status != "answered"
                         else any(_normalized(value) == _normalized(expected_value)
                                  for value in actual_values))

        required_artifact = record.get("minimum_source")
        citations = (actual or {}).get("citations", [])
        acceptable_citations = record.get("valid_citations")
        citation_matches = []
        if expected_status == "answered":
            if acceptable_citations is not None:
                citation_matches = [
                    expected for expected in acceptable_citations
                    if any(citation.get("artifact_id") == expected.get("artifact_id")
                           and citation.get("version_id") == expected.get("version_id")
                           and citation.get("locator") == expected.get("locator")
                           for citation in citations)
                ]
                citation_correct = bool(citation_matches)
            else:
                citation_correct = any(citation.get("artifact_id") == required_artifact
                                        for citation in citations)
        else:
            citation_correct = None
        grounded_recovery = (expected_status == "answered" and actual_status == "answered"
                             and value_correct and citation_correct)
        scored.append({
            "question_id": question_id,
            "expected_status": expected_status,
            "actual_status": actual_status,
            "status_correct": status_correct,
            "expected_answer_value": expected_value,
            "observed_answer_values": actual_values,
            "answer_value_correct": value_correct,
            "required_artifact_id": required_artifact,
            "acceptable_citations": acceptable_citations,
            "matched_acceptable_citations": citation_matches,
            "citation_match_rule": ("exact_artifact_id_version_id_and_locator"
                                    if acceptable_citations is not None
                                    else "artifact_id"),
            "cited_artifact_ids": sorted({c.get("artifact_id") for c in citations if c.get("artifact_id")}),
            "minimum_citation_correct": citation_correct,
            "grounded_recovery": grounded_recovery,
        })

    count = len(scored)
    answered_gold = sum(row["expected_status"] == "answered" for row in scored)
    predicted_answered = sum(row["actual_status"] == "answered" for row in scored)
    correctly_answered = sum(row["status_correct"] and row["expected_status"] == "answered" for row in scored)
    return {
        "annotation_version": annotations.get("annotation_version"),
        "protocol_version": annotations.get("protocol_version"),
        "dataset_id": annotations.get("dataset_id"),
        "annotator_count": annotations.get("annotator_count"),
        "scored_question_count": count,
        "status_correct_count": sum(row["status_correct"] for row in scored),
        "status_accuracy": sum(row["status_correct"] for row in scored) / count if count else None,
        "answered_precision": correctly_answered / predicted_answered if predicted_answered else None,
        "answered_recall": correctly_answered / answered_gold if answered_gold else None,
        "grounded_recovery_count": sum(row["grounded_recovery"] for row in scored),
        "gold_status_counts": dict(Counter(row["expected_status"] for row in scored)),
        "results": scored,
    }


def score_policies(policies: dict[str, dict], annotations: dict) -> dict[str, dict]:
    """Attach identical evaluator labels to each policy after replay."""
    return {name: score_policy(result, annotations) for name, result in policies.items()}
