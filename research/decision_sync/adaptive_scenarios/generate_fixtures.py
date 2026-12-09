"""Generate transparent synthetic replay fixtures for adaptive selection."""

from __future__ import annotations

import hashlib
import json
import sys
from dataclasses import asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from decision_sync.contracts import CatalogEntry, Observation, Question, Requirement
from decision_sync.replay import POLICIES, wire_bytes


OUT = ROOT / "research" / "decision_sync" / "adaptive_scenarios"
AS_OF = "2026-12-06T10:00:00Z"
SUBMITTED = "2026-12-06T09:00:00Z"
INCIDENTS = {
    "evidence_over_freshness": "synthetic-adaptive-window-1",
    "replan_after_verification": "synthetic-adaptive-window-2",
    "single_report_control": "synthetic-adaptive-control-1",
    "no_resolving_report_control": "synthetic-adaptive-control-2",
}


def _requirement(requirement_id: str, predicate: str, entity_id: str, location: str) -> Requirement:
    return Requirement(requirement_id, predicate, entity_id, location, ("synthetic_fixture",))


def _artifact(scenario_id: str, artifact_id: str, available_at: str,
              specs: list[tuple[Requirement, str, str]], payload_size: int = 512):
    incident_id = INCIDENTS[scenario_id]
    prefix = f"SYNTHETIC FIXTURE {scenario_id} {artifact_id}\n".encode("utf-8")
    content = prefix + b"x" * (payload_size - len(prefix))
    version_id = "v1"
    coverage = tuple(sorted({(req.predicate, req.entity_id, req.location) for req, _, _ in specs}))
    entry = CatalogEntry(
        artifact_id, artifact_id, version_id, incident_id, available_at,
        "synthetic_fixture", len(content), hashlib.sha256(content).hexdigest(), coverage,
    )
    observations = [Observation(
        artifact_id, version_id, incident_id, requirement.requirement_id,
        requirement.predicate, requirement.entity_id, requirement.location,
        value, available_at, "synthetic_fixture", locator,
    ) for requirement, value, locator in specs]
    return entry, content, observations


def _make_question(question_id: str, incident_id: str, text: str,
                   requirements: tuple[Requirement, ...]) -> Question:
    return Question(question_id, incident_id, text, SUBMITTED, requirements)


def _write_case(scenario_id: str, questions: list[Question],
                artifact_specs: list[tuple[str, str, list[tuple[Requirement, str, str]]]],
                labels: list[dict], downloads: int, purpose: str) -> None:
    entries, payloads = [], {}
    content_dir = OUT / scenario_id / "artifacts"
    content_dir.mkdir(parents=True, exist_ok=True)
    for artifact_id, available_at, specs in artifact_specs:
        entry, content, observations = _artifact(scenario_id, artifact_id, available_at, specs)
        content_path = content_dir / f"{artifact_id}.bin"
        content_path.write_bytes(content)
        entries.append(entry)
        payloads[artifact_id] = (content_path, observations)

    entries = sorted(entries, key=lambda item: (item.available_at, item.artifact_id))
    catalog_bytes = len(wire_bytes([asdict(item) for item in entries]))
    max_single_request = max(
        len(wire_bytes({"policy": policy().name, "action": "request", "ids": [entry.artifact_id]}))
        for policy in POLICIES for entry in entries
    )
    payload_size = entries[0].size_bytes
    byte_cap = catalog_bytes + downloads * (payload_size + max_single_request) + 1

    config = {
        "study": {
            "scenario_id": scenario_id,
            "data_basis": "Constructed synthetic fixture. No real incident, knowledge base, training data, or model is used.",
            "purpose": purpose,
            "fixture_generation": "python research/decision_sync/adaptive_scenarios/generate_fixtures.py",
        },
        "as_of": AS_OF,
        "byte_cap": byte_cap,
        "questions": [asdict(question) for question in questions],
        "artifacts": [{
            "content_path": path.relative_to(ROOT).as_posix(),
            "catalog": asdict(entry),
            "observations": [asdict(observation) for observation in observations],
        } for entry in entries for path, observations in [payloads[entry.artifact_id]]],
    }
    questions_by_id = {question.question_id: question for question in questions}
    for label in labels:
        if label.get("expected_status") != "answered":
            continue
        question = questions_by_id[label["question_id"]]
        required_ids = {requirement.requirement_id for requirement in question.requirements}
        expected_value = " ".join(label["expected_answer_value"].casefold().split())
        accepted = []
        for entry in entries:
            if entry.artifact_id != label.get("minimum_source"):
                continue
            _, observations = payloads[entry.artifact_id]
            for observation in observations:
                observed_value = " ".join(observation.value.casefold().split())
                if observation.requirement_id in required_ids and observed_value == expected_value:
                    accepted.append({
                        "artifact_id": observation.artifact_id,
                        "version_id": observation.version_id,
                        "locator": observation.source_locator,
                    })
        if not accepted:
            raise ValueError(f"No exact source citation found for {label['question_id']}.")
        label["valid_citations"] = accepted

    annotations = {
        "dataset_id": f"{scenario_id}-labels-v1",
        "annotation_version": 1,
        "protocol_version": 1,
        "annotator_count": 0,
        "records": labels,
    }
    case_dir = OUT / scenario_id
    (case_dir / "replay.json").write_text(json.dumps(config, indent=2), encoding="utf-8")
    (case_dir / "annotations.json").write_text(json.dumps(annotations, indent=2), encoding="utf-8")


def main() -> None:
    incident = INCIDENTS["evidence_over_freshness"]
    bridge = _requirement("bridge-17-open", "bridge_status", "bridge-17", "north-road")
    question = _make_question("q-bridge-17", incident,
                              "Does the evidence show Bridge 17 open at the reconnect time?", (bridge,))
    _write_case(
        "evidence_over_freshness", [question], [
            ("older-evidence", "2026-12-06T08:30:00Z", [(bridge, "open", "bridge table, row 17")]),
            ("newer-decoy", "2026-12-06T09:45:00Z", [(
                _requirement("unrelated-rainfall", "rainfall", "gauge-2", "north-road"),
                "heavy", "weather table, row 2",
            )]),
        ], [{
            "question_id": question.question_id,
            "expected_status": "answered",
            "expected_answer_value": "open",
            "minimum_source": "older-evidence",
        }], downloads=1,
        purpose="Tests whether evidence need can beat freshness when the byte cap allows only one of two individually affordable reports.",
    )

    incident = INCIDENTS["replan_after_verification"]
    a = _requirement("route-a", "route_status", "route-a", "east-district")
    b = _requirement("route-b", "route_status", "route-b", "east-district")
    c = _requirement("sector-c", "sector_status", "sector-c", "central-district")
    d = _requirement("sector-d", "sector_status", "sector-d", "central-district")
    route_question = _make_question("q-route-pair", incident,
        "Are both Route A and Route B passable?", (a, b))
    sector_question = _make_question("q-sector-pair", incident,
        "Are both Sector C and Sector D operational?", (c, d))
    _write_case(
        "replan_after_verification", [route_question, sector_question], [
            ("report-a-multi", "2026-12-06T09:30:00Z", [
                (a, "passable", "road table, Route A"),
                (b, "passable", "road table, Route B"),
                (c, "operational", "facility table, Sector C"),
            ]),
            ("report-b-newer", "2026-12-06T09:50:00Z", [
                (a, "passable", "road table, Route A"),
                (c, "operational", "facility table, Sector C"),
            ]),
            ("report-c-final", "2026-12-06T09:00:00Z", [
                (d, "operational", "facility table, Sector D"),
            ]),
        ], [{
            "question_id": route_question.question_id,
            "expected_status": "answered",
            "expected_answer_value": "passable",
            "minimum_source": "report-a-multi",
        }, {
            "question_id": sector_question.question_id,
            "expected_status": "answered",
            "expected_answer_value": "operational",
            "minimum_source": "report-c-final",
        }], downloads=2,
        purpose="Tests whether a first verified transfer removes already-satisfied needs so the policy changes its second report choice.",
    )

    incident = INCIDENTS["single_report_control"]
    control_a = _requirement("control-a", "lifeline_status", "route-10", "north-district")
    control_b = _requirement("control-b", "lifeline_status", "bridge-10", "north-district")
    single_question = _make_question("q-single-complete", incident,
        "Are Route 10 and Bridge 10 both open?", (control_a, control_b))
    _write_case(
        "single_report_control", [single_question], [
            ("complete-report", "2026-12-06T09:45:00Z", [
                (control_a, "open", "lifelines, Route 10"),
                (control_b, "open", "lifelines, Bridge 10"),
            ]),
            ("partial-report", "2026-12-06T09:15:00Z", [
                (control_a, "open", "lifelines, Route 10"),
            ]),
        ], [{
            "question_id": single_question.question_id,
            "expected_status": "answered",
            "expected_answer_value": "open",
            "minimum_source": "complete-report",
        }], downloads=1,
        purpose="Single-report control: one report alone contains all usable facts, so bundling should add no recovery.",
    )

    incident = INCIDENTS["no_resolving_report_control"]
    known = _requirement("known-fact", "road_status", "road-22", "west-district")
    absent = _requirement("absent-fact", "bridge_status", "bridge-22", "west-district")
    unresolved_question = _make_question("q-no-complete-evidence", incident,
        "Are Road 22 and Bridge 22 both open?", (known, absent))
    _write_case(
        "no_resolving_report_control", [unresolved_question], [
            ("partial-known-report", "2026-12-06T09:15:00Z", [
                (known, "open", "lifelines, Road 22"),
            ]),
            ("newer-unrelated-report", "2026-12-06T09:45:00Z", [(
                _requirement("unrelated-wind", "wind_status", "station-3", "west-district"),
                "high", "weather, station 3",
            )]),
        ], [{
            "question_id": unresolved_question.question_id,
            "expected_status": "pending",
            "expected_answer_value": None,
            "minimum_source": None,
        }], downloads=2,
        purpose="Unresolvable control: the required Bridge 22 fact is absent from every available file, so no download set can settle the question.",
    )
    print(f"Generated synthetic adaptive-selection fixtures in {OUT}")


if __name__ == "__main__":
    main()
