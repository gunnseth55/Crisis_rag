"""Command line entry points for the model-free decision-sync prototype."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from .contracts import CatalogEntry, Observation, Question, Requirement
from .policies import AdaptiveSequential, FreshnessFirst, SinglesAndPairs
from .replay import ReconnectReplay
from .store import DecisionStore


def _demo_data():
    now = "2026-12-06T10:00:00Z"
    req_a = Requirement("route_status", "access_status", "bridge-17", "north-road")
    req_b = Requirement("water_level", "water_level", "river-4", "north-road")
    question = Question("q-bridge", "incident-demo", "Is the north approach usable?", now,
                        (req_a, req_b), rule="all_requirements_satisfied")
    entries, payloads = [], {}
    specs = [
        ("report-access", "version-1", 1, req_a, "open", "bridge table, row 17"),
        ("report-water", "version-1", 2, req_b, "normal", "river table, row 4"),
    ]
    for artifact_id, version, hour, req, value, locator in specs:
        available = f"2026-12-06T{hour:02d}:00:00Z"
        content = (f"FICTIONAL DEMO ARTIFACT {artifact_id} {version}\n" + ("x" * 300)).encode("utf-8")
        entry = CatalogEntry(artifact_id, artifact_id, version, "incident-demo", available,
            "synthetic_report", len(content), hashlib.sha256(content).hexdigest(),
            ((req.predicate, req.entity_id, req.location),))
        observation = Observation(artifact_id, version, "incident-demo", req.requirement_id,
            req.predicate, req.entity_id, req.location, value, available, "synthetic_report", locator)
        entries.append(entry)
        payloads[artifact_id] = (content, [observation])
    # A newer but unrelated artifact checks that policies use metadata hints,
    # and that the fixture contains no answer labels in the catalog.
    content = b"FICTIONAL DEMO UNRELATED UPDATE " + b"z" * 500
    entries.append(CatalogEntry("report-unrelated", "report-unrelated", "version-1", "incident-demo",
        "2026-12-06T03:00:00Z", "synthetic_report", len(content), hashlib.sha256(content).hexdigest(),
        (("rainfall", "district-2", "east-road"),)))
    payloads["report-unrelated"] = (content, [])
    return now, question, entries, payloads


def _run(output_dir: Path, cap: int):
    output_dir.mkdir(parents=True, exist_ok=True)
    now, question, entries, payloads = _demo_data()
    results = {}
    for policy_type in (FreshnessFirst, AdaptiveSequential, SinglesAndPairs):
        db_path = output_dir / f"{policy_type.name}.sqlite3"
        if db_path.exists():
            db_path.unlink()
        store = DecisionStore(db_path)
        replay = ReconnectReplay(store, policy_type())
        result = replay.run_window([question], entries, payloads, now, cap)
        results[policy_type.name] = result
    run = {"run_type": "synthetic_demo", "as_of": now, "byte_cap": cap,
           "note": "All entities and evidence are fictional; this validates mechanics, not disaster performance.",
           "policies": results}
    (output_dir / "run.json").write_text(json.dumps(run, indent=2), encoding="utf-8")
    return run


def _load_replay_config(config_path: Path) -> tuple[str, list[Question], list[CatalogEntry], dict, int]:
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
    return raw["as_of"], questions, entries, payloads, int(raw["byte_cap"])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m decision_sync.cli")
    sub = parser.add_subparsers(dest="command", required=True)
    demo = sub.add_parser("demo", help="run the fictional model-free workflow")
    demo.add_argument("--output-dir", default="runs/demo")
    demo.add_argument("--byte-cap", type=int, default=2400)
    replay = sub.add_parser("replay", help="run all policies against a JSON replay config")
    replay.add_argument("--config", required=True)
    replay.add_argument("--output-dir", default="runs/replay")
    summary = sub.add_parser("summarize", help="print a compact summary for a saved run")
    summary.add_argument("--run-dir", required=True)
    args = parser.parse_args(argv)

    out = Path(args.output_dir) if args.command in {"demo", "replay"} else None
    if args.command == "demo":
        result = _run(out, args.byte_cap)
        print(json.dumps({name: {"bytes_used": p["bytes_used"], "stopping_reason": p["stopping_reason"],
                                "final_status": p["decisions"].get("q-bridge", [{}])[-1].get("status")}
                          for name, p in result["policies"].items()}, indent=2))
        print(f"Full replay written to {out / 'run.json'}")
        return 0
    if args.command == "replay":
        at, questions, catalog, payloads, cap = _load_replay_config(Path(args.config))
        out.mkdir(parents=True, exist_ok=True)
        results = {}
        for policy_type in (FreshnessFirst, AdaptiveSequential, SinglesAndPairs):
            db_path = out / f"{policy_type.name}.sqlite3"
            if db_path.exists():
                db_path.unlink()
            results[policy_type.name] = ReconnectReplay(DecisionStore(db_path), policy_type()).run_window(
                questions, catalog, payloads, at, cap)
        run = {"run_type": "configured_replay", "as_of": at, "byte_cap": cap, "policies": results}
        (out / "run.json").write_text(json.dumps(run, indent=2), encoding="utf-8")
        print(f"Replay written to {out / 'run.json'}")
        return 0
    run = json.loads((Path(args.run_dir) / "run.json").read_text(encoding="utf-8"))
    compact = {name: {"bytes_used": value["bytes_used"], "byte_cap": value["byte_cap"],
                      "stopping_reason": value["stopping_reason"]}
               for name, value in run["policies"].items()}
    print(json.dumps(compact, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

