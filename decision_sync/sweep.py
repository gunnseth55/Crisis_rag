"""Run a predeclared byte-cap sweep across replay policies."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .cli import POLICY_EXPLANATIONS, _load_replay_config, _summarize_policy
from .replay import POLICIES, ReconnectReplay
from .scoring import score_policies
from .store import DecisionStore


def _resolve(root: Path, value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else root / path


def run_sweep(plan_path: Path, output_dir: Path) -> dict:
    root = Path.cwd()
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    output_dir.mkdir(parents=True, exist_ok=True)
    cases = {}

    for case in plan["cases"]:
        config_path = _resolve(root, case["replay_config"])
        at, questions, catalog, payloads, _, study = _load_replay_config(config_path)
        questions_by_id = {question.question_id: question for question in questions}
        case_output = {}

        for cap in case["caps_bytes"]:
            cap_dir = output_dir / case["case_id"] / f"cap-{cap}"
            cap_dir.mkdir(parents=True, exist_ok=True)
            policy_results = {}

            for policy_type in POLICIES:
                db_path = cap_dir / f"{policy_type.name}.sqlite3"
                if db_path.exists():
                    db_path.unlink()
                raw = ReconnectReplay(DecisionStore(db_path), policy_type()).run_window(
                    questions, catalog, payloads, at, int(cap)
                )
                policy_results[policy_type.name] = _summarize_policy(raw, questions_by_id)
                # The consolidated JSON retains decisions, exact citations,
                # transfers, and traces; the bulky per-run SQLite stores are
                # transient and would duplicate full PDFs many times.
                db_path.unlink()

            outcomes = {
                question.question_id: {
                    name: result["question_results"].get(question.question_id, {}).get(
                        "final_status", "unavailable"
                    )
                    for name, result in policy_results.items()
                }
                for question in questions
            }
            recovery_counts = {
                name: result["recovered_count"] for name, result in policy_results.items()
            }
            cap_result = {
                "byte_cap": int(cap),
                "outcome_by_question": outcomes,
                "recovered_with_citations_count_by_policy": recovery_counts,
                "comparisons": {
                    "adaptive_minus_smallest_recoveries": (
                        recovery_counts["adaptive_sequential"]
                        - recovery_counts["smallest_affordable"]
                    ),
                    "adaptive_minus_frozen_ranking_recoveries": (
                        recovery_counts["adaptive_sequential"]
                        - recovery_counts["frozen_evidence_ranking"]
                    ),
                    "smallest_minus_adaptive_bytes_saved": (
                        policy_results["smallest_affordable"]["bytes_used"]
                        - policy_results["adaptive_sequential"]["bytes_used"]
                    ),
                    "frozen_minus_adaptive_bytes_saved": (
                        policy_results["frozen_evidence_ranking"]["bytes_used"]
                        - policy_results["adaptive_sequential"]["bytes_used"]
                    ),
                },
                "policies": policy_results,
            }

            if case.get("label_status") == "constructed_synthetic_fixture":
                annotation_path = _resolve(root, case["annotations"])
                annotations = json.loads(annotation_path.read_text(encoding="utf-8"))
                cap_result["annotation_scoring_by_policy"] = score_policies(
                    policy_results, annotations
                )
            else:
                cap_result["annotation_scoring_by_policy"] = None
                cap_result["score_gate"] = case["label_status"]

            case_output[str(cap)] = cap_result

        cases[case["case_id"]] = {
            "replay_config": case["replay_config"],
            "as_of": at,
            "study": study,
            "catalog_artifact_ids": [entry.artifact_id for entry in catalog],
            "question_ids": [question.question_id for question in questions],
            "starting_evidence": "empty; each policy-cap combination uses a new store",
            "label_status": case["label_status"],
            "caps_bytes": list(case["caps_bytes"]),
            "cap_results": case_output,
        }

    result = {
        "run_type": "predeclared_policy_baseline_sweep",
        "study_id": plan["study_id"],
        "predeclared_on": plan["predeclared_on"],
        "policy_definitions": POLICY_EXPLANATIONS,
        "conditions": plan["conditions"],
        "pooled_scores": None,
        "pooling_note": "No cross-case pooled scores are calculated. Historical human-review-gated cases remain descriptive.",
        "cases": cases,
    }
    (output_dir / "policy_baseline_sweep.json").write_text(
        json.dumps(result, indent=2), encoding="utf-8"
    )
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the predeclared policy baseline cap sweep")
    parser.add_argument(
        "--plan",
        default="research/decision_sync/policy_baseline_sweep_v1.json",
    )
    parser.add_argument("--output-dir", default="runs/policy-baselines-v1")
    args = parser.parse_args(argv)
    result = run_sweep(Path(args.plan), Path(args.output_dir))
    print(f"Policy baseline sweep written to {Path(args.output_dir) / 'policy_baseline_sweep.json'}")
    print(f"Cases: {len(result['cases'])}; policies: {len(POLICIES)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
