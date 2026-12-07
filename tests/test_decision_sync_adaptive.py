"""Integration checks for controlled adaptive-selection scenarios and controls."""

import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCENARIOS = ROOT / "research" / "decision_sync" / "adaptive_scenarios"


def _run_scenario(tmp_path: Path, scenario_id: str) -> dict:
    scenario_dir = SCENARIOS / scenario_id
    output_dir = tmp_path / scenario_id
    subprocess.run([
        sys.executable, "-m", "decision_sync.cli", "replay",
        "--config", str(scenario_dir / "replay.json"),
        "--annotations", str(scenario_dir / "annotations.json"),
        "--output-dir", str(output_dir),
    ], cwd=ROOT, check=True, capture_output=True, text=True)
    return json.loads((output_dir / "run.json").read_text(encoding="utf-8"))


def _policies(run: dict) -> dict:
    return run["scenarios"]["configured"]["policies"]


def test_adaptive_chooses_evidence_over_newer_affordable_decoy(tmp_path):
    run = _run_scenario(tmp_path, "evidence_over_freshness")
    policies = _policies(run)

    assert run["data_basis"].startswith("Constructed synthetic fixture")
    assert policies["freshness_first"]["transfers"][0]["artifact_id"] == "newer-decoy"
    assert policies["freshness_first"]["pending"] == ["q-bridge-17"]
    assert policies["adaptive_sequential"]["transfers"][0]["artifact_id"] == "older-evidence"
    assert policies["adaptive_sequential"]["recovered_with_citations"] == ["q-bridge-17"]
    assert run["scenarios"]["configured"]["annotation_scoring_by_policy"]["adaptive_sequential"]["grounded_recovery_count"] == 1


def test_adaptive_replans_after_first_transfer_is_verified(tmp_path):
    run = _run_scenario(tmp_path, "replan_after_verification")
    policies = _policies(run)
    adaptive = policies["adaptive_sequential"]

    assert [item["artifact_id"] for item in adaptive["transfers"]] == [
        "report-a-multi", "report-c-final",
    ]
    assert adaptive["selection_trace"][1]["pending_question_ids"] == ["q-sector-pair"]
    assert adaptive["selection_trace"][1]["unmet_requirement_ids"] == ["sector-d"]
    assert adaptive["selection_trace"][0]["candidate_artifact_ids"] == [
        "report-a-multi", "report-b-newer", "report-c-final",
    ]
    assert adaptive["selection_trace"][1]["candidate_artifact_ids"] == [
        "report-b-newer", "report-c-final",
    ]
    assert adaptive["selection_trace"][1]["selected_artifact_ids"] == ["report-c-final"]
    assert adaptive["recovered_count"] == 2
    sector_citations = adaptive["question_results"]["q-sector-pair"]["citations"]
    assert {citation["artifact_id"] for citation in sector_citations} == {
        "report-a-multi", "report-c-final",
    }
    assert [item["artifact_id"] for item in policies["freshness_first"]["transfers"]] == [
        "report-b-newer", "report-a-multi",
    ]
    assert policies["freshness_first"]["pending"] == ["q-sector-pair"]


def test_single_report_control_needs_no_bundle_gain(tmp_path):
    run = _run_scenario(tmp_path, "single_report_control")
    scenario = run["scenarios"]["configured"]

    assert scenario["recovery_count_by_policy"] == {
        "freshness_first": 1,
        "adaptive_sequential": 1,
        "singles_and_pairs": 1,
    }
    assert scenario["joint_minus_adaptive_recoveries"] == 0
    assert all(
        policy["transfers"][0]["artifact_id"] == "complete-report"
        for policy in scenario["policies"].values()
    )


def test_no_available_report_can_settle_control_question(tmp_path):
    run = _run_scenario(tmp_path, "no_resolving_report_control")
    scenario = run["scenarios"]["configured"]

    assert scenario["recovery_count_by_policy"] == {
        "freshness_first": 0,
        "adaptive_sequential": 0,
        "singles_and_pairs": 0,
    }
    assert all(
        policy["pending"] == ["q-no-complete-evidence"]
        for policy in scenario["policies"].values()
    )
    assert [item["artifact_id"] for item in scenario["policies"]["adaptive_sequential"]["transfers"]] == [
        "partial-known-report",
    ]
    assert [item["artifact_id"] for item in scenario["policies"]["singles_and_pairs"]["transfers"]] == [
        "partial-known-report",
    ]
