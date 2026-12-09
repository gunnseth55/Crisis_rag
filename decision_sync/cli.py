"""Command line entry points for the model-free decision-sync prototype."""

from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import asdict
from pathlib import Path

from .contracts import CatalogEntry, Observation, Question, Requirement
from .replay import POLICIES, ReconnectReplay, wire_bytes
from .scoring import score_policies
from .store import DecisionStore


def _make_artifact(artifact_id, available_at, size_bytes, coverage, observation_specs):
    content = (f"FICTIONAL RESEARCH ARTIFACT {artifact_id}\n".encode("utf-8")
               + b"x" * max(0, size_bytes - len(f"FICTIONAL RESEARCH ARTIFACT {artifact_id}\n")))
    entry = CatalogEntry(artifact_id, artifact_id, "version-1", "incident-demo", available_at,
        "synthetic_report", len(content), hashlib.sha256(content).hexdigest(), tuple(coverage))
    observations = [Observation(artifact_id, "version-1", "incident-demo", requirement_id,
        predicate, entity_id, location, value, available_at, "synthetic_report", locator)
        for requirement_id, predicate, entity_id, location, value, locator in observation_specs]
    return entry, (content, observations)


def _demo_batches():
    now = "2026-12-06T10:00:00Z"
    questions = []
    specs_a, specs_b = [], []
    req_a_cov, req_b_cov = ("access_status", "bridge-17", "north-road"), ("water_level", "river-4", "north-road")
    for index in (1, 2):
        req_a = Requirement(f"q{index}-access", *req_a_cov)
        req_b = Requirement(f"q{index}-water", *req_b_cov)
        questions.append(Question(f"q-complementary-{index}", "incident-demo",
            f"Is approach {index} safe to use?", now, (req_a, req_b)))
        specs_a.append((req_a.requirement_id, req_a.predicate, req_a.entity_id, req_a.location,
                        "open", f"bridge table, row {index}"))
        specs_b.append((req_b.requirement_id, req_b.predicate, req_b.entity_id, req_b.location,
                        "normal", f"river table, row {index}"))

    # A high-yield update makes partial progress on five other questions.
    # Their second requirement has no matching artifact, so it cannot resolve them.
    decoy_specs, decoy_coverage = [], []
    for index in range(1, 6):
        first = Requirement(f"q-partial-{index}-observed", "debris_status", f"sector-{index}", "east-road")
        second = Requirement(f"q-partial-{index}-missing", "bridge_status", f"crossing-{index}", "east-road")
        questions.append(Question(f"q-partial-{index}", "incident-demo", "Is this crossing passable?",
                                  now, (first, second)))
        decoy_coverage.append((first.predicate, first.entity_id, first.location))
        decoy_specs.append((first.requirement_id, first.predicate, first.entity_id, first.location,
                            "debris reported", f"debris table, row {index}"))
    impossible = Requirement("q-impossible-req", "road_status", "tunnel-99", "west-road")
    questions.append(Question("q-impossible", "incident-demo", "Is tunnel 99 open?", now, (impossible,)))

    access, payload_access = _make_artifact("report-access", "2026-12-06T01:00:00Z", 350,
        (req_a_cov,), specs_a)
    water, payload_water = _make_artifact("report-water", "2026-12-06T02:00:00Z", 350,
        (req_b_cov,), specs_b)
    debris, payload_debris = _make_artifact("report-debris", "2026-12-06T04:00:00Z", 400,
        decoy_coverage, decoy_specs)
    main = (questions, [access, water, debris], {
        access.artifact_id: payload_access, water.artifact_id: payload_water,
        debris.artifact_id: payload_debris,
    })

    # In this second batch every policy should choose the one shared artifact;
    # the impossible question remains pending for all of them.
    tie_requirement_a = Requirement("tie-a", "shelter_open", "shelter-7", "river-district")
    tie_requirement_b = Requirement("tie-b", "shelter_open", "shelter-7", "river-district")
    tie_question_a = Question("q-tie-1", "incident-demo", "Is shelter 7 open?", now, (tie_requirement_a,))
    tie_question_b = Question("q-tie-2", "incident-demo", "Can shelter 7 receive people?", now, (tie_requirement_b,))
    tie_impossible = Question("q-tie-impossible", "incident-demo", "Is the west clinic open?", now,
        (Requirement("tie-missing", "facility_open", "clinic-4", "west-district"),))
    tie_tuple = ("shelter_open", "shelter-7", "river-district")
    tie_entry, tie_payload = _make_artifact("shared-shelter-update", "2026-12-06T04:00:00Z", 350,
        (tie_tuple,), [("tie-a", *tie_tuple, "open", "shelter register, row 7"),
                      ("tie-b", *tie_tuple, "open", "shelter register, row 7")])
    tie = ([tie_question_a, tie_question_b, tie_impossible], [tie_entry],
           {tie_entry.artifact_id: tie_payload})
    return now, {"complementary_and_unresolvable": main, "tie_and_unresolvable": tie}


POLICY_EXPLANATIONS = {
    "freshness_first": "Selects the newest affordable update, then reassesses.",
    "smallest_affordable": "Selects the affordable update with the smallest PDF, ignoring evidence coverage, then reassesses.",
    "adaptive_sequential": "Selects one update using currently unmet requirement coverage per byte, then reranks after reassessment.",
    "frozen_evidence_ranking": "Ranks affordable updates once by initial unmet requirement coverage per byte, then follows that fixed order while reassessing answers.",
    "singles_and_pairs": "Compares affordable single updates and pairs, prioritizing estimated completed questions per byte; partial coverage breaks ties.",
}


def _question_details(question: Question) -> dict:
    return {"question_id": question.question_id, "text": question.text,
            "incident_id": question.incident_id, "submitted_at": question.submitted_at,
            "decision_rule": question.rule,
            "requirements": [{"requirement_id": r.requirement_id, "predicate": r.predicate,
                              "entity_id": r.entity_id, "location": r.location,
                              "allowed_source_classes": list(r.allowed_source_classes),
                              "valid_for_seconds": r.valid_for_seconds, "context": r.context,
                              "answer_label": r.answer_label}
                             for r in question.requirements]}


def _summarize_policy(result: dict, questions_by_id: dict[str, Question]) -> dict:
    decisions = result.get("decisions", {})
    final = {qid: revisions[-1] for qid, revisions in decisions.items() if revisions} if isinstance(decisions, dict) else {}
    recovered = sorted(qid for qid, decision in final.items()
                       if decision["status"] == "answered" and decision["citations"])
    readable_results = {}
    for qid, revisions in decisions.items() if isinstance(decisions, dict) else []:
        if not revisions:
            continue
        initial, latest = revisions[0], revisions[-1]
        readable_results[qid] = {
            "question": questions_by_id[qid].text if qid in questions_by_id else None,
            "initial_status": initial["status"],
            "final_status": latest["status"],
            "answer": latest["answer"],
            "requirements": [{
                "requirement_id": item["requirement_id"],
                "status": item["reason"],
                "evidence": ({"value": item["observation"]["value"],
                              "artifact_id": item["observation"]["artifact_id"],
                              "version_id": item["observation"]["version_id"],
                              "source_locator": item["observation"]["source_locator"]}
                             if item["observation"] else None),
            } for item in latest["requirements"]],
            "citations": latest["citations"],
            "revision_count": len(revisions) - 1,
        }
    transfers = [{"artifact_id": event["artifact_id"],
                  "bytes": event["bytes_delta"],
                  "request_bytes": event["details"]["request_bytes"],
                  "artifact_bytes": event["details"]["artifact_bytes"]}
                 for event in result.get("events", []) if event["event_type"] == "artifact_transferred"]
    selection_trace = [event["details"] for event in result.get("events", [])
                       if event["event_type"] == "policy_selected"]
    return {"bytes_used": result["bytes_used"], "byte_cap": result["byte_cap"],
            "stopping_reason": result["stopping_reason"], "recovered_with_citations": recovered,
            "recovered_count": len(recovered),
            "transfers": transfers, "selection_trace": selection_trace,
            "pending": sorted(qid for qid, decision in final.items() if decision["status"] == "pending"),
            "question_results": readable_results}


def _run(output_dir: Path, cap_override: int | None):
    output_dir.mkdir(parents=True, exist_ok=True)
    now, batches = _demo_batches()
    results = {}
    catalog_costs = [len(wire_bytes([asdict(e) for e in sorted(entries, key=lambda e: (e.available_at, e.artifact_id))]))
                     for _, entries, _ in batches.values()]
    common_cap = cap_override if cap_override is not None else max(catalog_costs) + 920
    for scenario, (questions, entries, payloads) in batches.items():
        cap = common_cap
        policy_results = {}
        question_map = {q.question_id: q for q in questions}
        for policy_type in POLICIES:
            db_path = output_dir / f"{scenario}-{policy_type.name}.sqlite3"
            if db_path.exists():
                db_path.unlink()
            result = ReconnectReplay(DecisionStore(db_path), policy_type()).run_window(
                questions, entries, payloads, now, cap)
            policy_results[policy_type.name] = result
        outcomes = {}
        for question in questions:
            outcomes[question.question_id] = {
                name: result.get("decisions", {}).get(question.question_id, [{}])[-1].get("status", "unavailable")
                for name, result in policy_results.items()
            }
        ties = sorted(qid for qid, values in outcomes.items() if len(set(values.values())) == 1)
        recovery_counts = {name: _summarize_policy(result, question_map)["recovered_count"]
                           for name, result in policy_results.items()}
        readable_policies = {name: _summarize_policy(result, question_map)
                             for name, result in policy_results.items()}
        results[scenario] = {"byte_cap": cap,
                             "questions": [_question_details(q) for q in questions],
                             "outcome_by_question": outcomes, "tied_questions": ties,
                             "recovery_count_by_policy": recovery_counts,
                             "joint_minus_adaptive_recoveries": recovery_counts["singles_and_pairs"] - recovery_counts["adaptive_sequential"],
                             "policies": readable_policies}
    run = {"run_type": "synthetic_comparison", "as_of": now,
           "data_basis": "Questions, catalog entries, artifact bytes, observations, and evidence values are fictional fixtures defined in decision_sync/cli.py.",
           "model_or_knowledge_base_used": False,
           "interpretation": "This run demonstrates deterministic workflow mechanics under constructed inputs. It is not evidence of real-world or Crisis_RAG answer accuracy, and the fixtures were chosen to expose a possible joint-selection advantage.",
           "policy_definitions": POLICY_EXPLANATIONS,
           "scenarios": results}
    (output_dir / "run.json").write_text(json.dumps(run, indent=2), encoding="utf-8")
    return run


def _load_replay_config(config_path: Path) -> tuple[str, list[Question], list[CatalogEntry], dict, int, dict]:
    raw = json.loads(config_path.read_text(encoding="utf-8"))
    questions = []
    for q in raw["questions"]:
        requirements = tuple(Requirement(**{**r, "allowed_source_classes": tuple(r.get("allowed_source_classes", ()))}) for r in q.pop("requirements"))
        questions.append(Question(**{**q, "requirements": requirements}))
    entries, payloads = [], {}
    for item in raw["artifacts"]:
        content = Path(item["content_path"]).read_bytes()
        entry = CatalogEntry(**{**item["catalog"], "coverage": tuple(tuple(x) for x in item["catalog"].get("coverage", ()))})
        observations = [Observation(**obs) for obs in item.get("observations", [])]
        entries.append(entry)
        payloads[entry.artifact_id] = (content, observations)
    return raw["as_of"], questions, entries, payloads, int(raw["byte_cap"]), raw.get("study", {})


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m decision_sync.cli")
    sub = parser.add_subparsers(dest="command", required=True)
    demo = sub.add_parser("demo", help="run the fictional model-free workflow")
    demo.add_argument("--output-dir", default="runs/demo")
    demo.add_argument("--byte-cap", type=int, default=None,
                      help="override the fixture-calibrated common cap (application-layer bytes)")
    replay = sub.add_parser("replay", help="run all policies against a JSON replay config")
    replay.add_argument("--config", required=True)
    replay.add_argument("--output-dir", default="runs/replay")
    replay.add_argument("--annotations", default=None,
                        help="optional evaluator JSON scored after replay; labels are never passed to policies")
    summary = sub.add_parser("summarize", help="print a compact summary for a saved run")
    summary.add_argument("--run-dir", required=True)
    args = parser.parse_args(argv)

    out = Path(args.output_dir) if args.command in {"demo", "replay"} else None
    if args.command == "demo":
        result = _run(out, args.byte_cap)
        compact = {scenario: {"byte_cap": item["byte_cap"],
                              "tied_questions": item["tied_questions"],
                              "recovery_count_by_policy": item["recovery_count_by_policy"],
                              "joint_minus_adaptive_recoveries": item["joint_minus_adaptive_recoveries"],
                              "policies": {name: {"bytes_used": policy_result["bytes_used"],
                                                  "recovered_count": policy_result["recovered_count"],
                                                  "recovered_with_citations": policy_result["recovered_with_citations"],
                                                  "transfers": policy_result["transfers"],
                                                  "pending": policy_result["pending"]}
                                           for name, policy_result in item["policies"].items()}}
                   for scenario, item in result["scenarios"].items()}
        print(json.dumps(compact, indent=2))
        print(f"Full replay written to {out / 'run.json'}")
        return 0
    if args.command == "replay":
        at, questions, catalog, payloads, cap, study = _load_replay_config(Path(args.config))
        out.mkdir(parents=True, exist_ok=True)
        results = {}
        question_map = {q.question_id: q for q in questions}
        for policy_type in POLICIES:
            db_path = out / f"{policy_type.name}.sqlite3"
            if db_path.exists():
                db_path.unlink()
            raw_result = ReconnectReplay(DecisionStore(db_path), policy_type()).run_window(
                questions, catalog, payloads, at, cap)
            results[policy_type.name] = _summarize_policy(raw_result, question_map)
        annotations = None
        scoring = None
        if args.annotations:
            annotations = json.loads(Path(args.annotations).read_text(encoding="utf-8"))
            scoring = score_policies(results, annotations)
        outcomes = {question.question_id: {
            name: result["question_results"].get(question.question_id, {}).get("final_status", "unavailable")
            for name, result in results.items()
        } for question in questions}
        recovery_counts = {name: result["recovered_count"] for name, result in results.items()}
        tied_questions = sorted(qid for qid, values in outcomes.items() if len(set(values.values())) == 1)
        run = {"run_type": "configured_replay", "as_of": at,
               "data_basis": study.get("data_basis", "Configured replay data supplied by the user."),
               **({"study": study} if study else {}),
               "model_or_knowledge_base_used": False,
               "interpretation": "This command evaluates supplied observations and catalog metadata; it does not query the RAG knowledge base or a language model.",
               "scoring_basis": ("Evaluator annotations are applied after replay; expected labels do not enter policy selection."
                                 if annotations is not None else "No evaluator annotations supplied; outcomes are descriptive only."),
               "policy_definitions": POLICY_EXPLANATIONS,
               "scenarios": {"configured": {
                   "byte_cap": cap,
                   "questions": [_question_details(q) for q in questions],
                   "outcome_by_question": outcomes,
                   "tied_questions": tied_questions,
                   "recovery_count_by_policy": recovery_counts,
                   "joint_minus_adaptive_recoveries": recovery_counts["singles_and_pairs"] - recovery_counts["adaptive_sequential"],
                   "policies": results,
                   **({"annotation_scoring_by_policy": scoring,
                      "annotation_dataset": {"dataset_id": annotations.get("dataset_id"),
                                             "annotation_version": annotations.get("annotation_version"),
                                             "protocol_version": annotations.get("protocol_version"),
                                             "annotator_count": annotations.get("annotator_count"),
                                             "independent_review": annotations.get("independent_review")}}
                      if scoring is not None else {}),
               }}}
        (out / "run.json").write_text(json.dumps(run, indent=2), encoding="utf-8")
        print(f"Replay written to {out / 'run.json'}")
        return 0
    run = json.loads((Path(args.run_dir) / "run.json").read_text(encoding="utf-8"))
    compact = {scenario: {"byte_cap": item["byte_cap"],
                          "tied_questions": item.get("tied_questions", []),
                          "recovery_count_by_policy": item.get("recovery_count_by_policy", {}),
                          "joint_minus_adaptive_recoveries": item.get("joint_minus_adaptive_recoveries"),
                          "annotation_scoring_by_policy": {
                              name: {key: score.get(key) for key in (
                                  "status_correct_count", "scored_question_count", "status_accuracy",
                                  "grounded_recovery_count", "answered_precision", "answered_recall")}
                              for name, score in item.get("annotation_scoring_by_policy", {}).items()
                          },
                          "policies": {name: {"bytes_used": value["bytes_used"],
                                              "recovered_count": value["recovered_count"],
                                              "recovered_with_citations": value["recovered_with_citations"],
                                              "transfers": value["transfers"], "pending": value["pending"],
                                              "selection_trace": value.get("selection_trace", [])}
                                       for name, value in item["policies"].items()}}
               for scenario, item in run["scenarios"].items()}
    print(json.dumps(compact, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

