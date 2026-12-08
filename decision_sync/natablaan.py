"""Historical dashboard adapter for the three versioned Natablaan SitReps."""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timedelta, timezone
from functools import partial
from pathlib import Path
from threading import RLock
from uuid import uuid4

from .contracts import CatalogEntry, Observation, Question, Requirement, timestamp
from .policies import AdaptiveSequential, FreshnessFirst, SinglesAndPairs
from .replay import ReconnectReplay
from .scoring import score_policies
from .store import DecisionStore

REPO_ROOT = Path(__file__).resolve().parents[1]
CASE_DIR = REPO_ROOT / "research/decision_sync/mirasol"
DATA_DIR = REPO_ROOT / "data/decision_sync/natablaan"
ENTITY = "K0344+990"
LOCATION = "Natablaan, Santa Lucia, Ilocos Sur"
INCIDENT_ID = "mirasol-nando-opong-2025"
SUBMITTED_AT = "2025-09-23T12:00:00Z"
PHT = timezone(timedelta(hours=8))
_RUN_LOCK = RLock()

REPORTS = {
    "ahacentre-mirasol-sitrep-10": {
        "number": 10,
        "version": "sitrep-10-asof-2025-09-23T22:00:00Z",
        "available_at": "2025-09-23T22:00:00Z",
        "filename": "sitrep_10_2025-09-24.pdf",
        "pdf_page": 54,
        "printed_page": "51/141",
    },
    "ahacentre-mirasol-sitrep-17": {
        "number": 17,
        "version": "sitrep-17-asof-2025-09-25T22:00:00Z",
        "available_at": "2025-09-25T22:00:00Z",
        "filename": "sitrep_17_2025-09-26.pdf",
        "pdf_page": 72,
        "printed_page": "69/230",
    },
    "ahacentre-mirasol-sitrep-29": {
        "number": 29,
        "version": "sitrep-29-asof-2025-09-28T22:00:00Z",
        "available_at": "2025-09-28T22:00:00Z",
        "filename": "sitrep_29_2025-09-29.pdf",
        "pdf_page": 120,
        "printed_page": "117/390",
    },
}
SNAPSHOTS = {
    "SitRep #10": "ahacentre-mirasol-sitrep-10",
    "SitRep #17": "ahacentre-mirasol-sitrep-17",
    "SitRep #29 (shared window)": "ahacentre-mirasol-sitrep-29",
}

REOPENING = Requirement(
    "natablaan-reopening-time", "reported_reopening_time", ENTITY, LOCATION,
    ("ndrrmc_sitrep",), answer_label="Reported reopening time",
)
PASSABILITY = Requirement(
    "natablaan-current-passability", "road_passability", ENTITY, LOCATION,
    ("ndrrmc_sitrep",), valid_for_seconds=86_400,
    answer_label="Reported road status",
)

QUESTIONS = (
    Question(
        "mirasol-natablaan-reopening-time", INCIDENT_ID,
        "What reopening time was reported for K0344+990 in Natablaan?",
        SUBMITTED_AT, (REOPENING,),
    ),
    Question(
        "mirasol-natablaan-current-passability", INCIDENT_ID,
        "Was K0344+990 in Natablaan passable at this report's as-of time?",
        SUBMITTED_AT, (PASSABILITY,),
    ),
)
POLICIES = (FreshnessFirst, AdaptiveSequential, SinglesAndPairs)


def _parse_pht_timestamp(date_text: str, time_text: str) -> str:
    date_match = re.fullmatch(r"\s*(\d{1,2})\s+([A-Za-z]+)\s+(\d{4})\s*", date_text)
    time_match = re.fullmatch(r"\s*(\d{1,2}:\d{2})\s*(am|pm)\s*", time_text, re.IGNORECASE)
    if not date_match or not time_match:
        raise ValueError(f"Could not parse date/time cells: {date_text!r} / {time_text!r}")
    parsed = datetime.strptime(
        f"{date_match[1]} {date_match[2]} {date_match[3]} {time_match[1]} {time_match[2].upper()}",
        "%d %B %Y %I:%M %p",
    ).replace(tzinfo=PHT)
    return timestamp(parsed)


def extract_observations(entry: CatalogEntry, content: bytes) -> list[Observation]:
    """Extract the named road row from its known table page in the PDF."""
    import fitz

    spec = REPORTS[entry.artifact_id]
    with fitz.open(stream=content, filetype="pdf") as pdf:
        if spec["pdf_page"] > len(pdf):
            raise ValueError(f"SitRep #{spec['number']} has no PDF page {spec['pdf_page']}.")
        words = pdf[spec["pdf_page"] - 1].get_text("words")

    header = sorted(
        (word for word in words if word[4] in {"STATUS", "DATE", "TIME"} and word[1] < 30),
        key=lambda word: word[0],
    )
    if [word[4] for word in header] != ["STATUS", "DATE", "TIME", "DATE", "TIME"]:
        raise ValueError(f"Road table header could not be identified on PDF page {spec['pdf_page']}.")
    status_x, passable_date_x, passable_time_x, not_passable_date_x, not_passable_time_x = (
        word[0] for word in header
    )

    entity_rows = [word for word in words if word[4] == ENTITY and word[0] < status_x]
    matching_rows = []
    for entity_word in entity_rows:
        row = [word for word in words if entity_word[1] - 1 <= word[1] < entity_word[1] + 14]
        if any(word[4] == "Natablaan" and word[0] < status_x
               and abs(word[1] - entity_word[1]) < 1.5 for word in row):
            matching_rows.append((entity_word, row))
    if len(matching_rows) != 1:
        raise ValueError(f"Expected one {ENTITY} row for Natablaan on PDF page {spec['pdf_page']}.")
    entity_word, row = matching_rows[0]
    row.sort(key=lambda word: (round(word[1], 1), word[0]))

    status_cell = [word[4] for word in row if status_x - 1 <= word[0] < passable_date_x - 1]
    status_code = next((word for word in status_cell if word in {"PATV", "NPATV"}), None)
    status_labels = {
        "PATV": "PATV - PASSABLE ALL TYPES VEHICLES",
        "NPATV": "NPATV - NOT PASSABLE ALL TYPES VEHICLES",
    }
    if status_code not in status_labels:
        raise ValueError(f"Unsupported road status on PDF page {spec['pdf_page']}: {status_cell!r}")

    if status_code == "PATV":
        date_start, time_start, next_column = passable_date_x, passable_time_x, not_passable_date_x
    else:
        date_start, time_start, next_column = not_passable_date_x, not_passable_time_x, 751
    date_text = " ".join(word[4] for word in row if date_start - 1 <= word[0] < time_start - 1)
    time_text = " ".join(word[4] for word in row if time_start - 1 <= word[0] < next_column - 1)
    observed_at = _parse_pht_timestamp(date_text, time_text)
    locator = (
        f"SitRep #{spec['number']}, Page {spec['printed_page']} (PDF p. {spec['pdf_page']}), "
        f"Roads and Bridges table, {ENTITY} row"
    )

    observations = [Observation(
        entry.artifact_id, entry.version_id, entry.incident_id,
        "natablaan-current-passability", "road_passability", ENTITY, LOCATION,
        status_labels[status_code], observed_at, entry.source_class, locator,
    )]
    if status_code == "PATV":
        local_time = datetime.fromisoformat(observed_at.replace("Z", "+00:00")).astimezone(PHT)
        reopening_value = local_time.strftime("%Y-%m-%d %H:%M PHT")
        reopening_locator = (
            locator + "; passable " + f"{local_time.day} {local_time.strftime('%B %Y %H:%M')}"
            + "; remarks: Water Subsided as of September 23, 2025, 7:00 AM"
        )
        observations.append(Observation(
            entry.artifact_id, entry.version_id, entry.incident_id,
            "natablaan-reopening-time", "reported_reopening_time", ENTITY, LOCATION,
            reopening_value, observed_at, entry.source_class, reopening_locator,
        ))
    return observations


def _build_available(snapshot_artifact_id: str):
    snapshot = REPORTS[snapshot_artifact_id]
    as_of = snapshot["available_at"]
    catalog: list[CatalogEntry] = []
    payloads: dict[str, tuple[bytes, list[Observation]]] = {}
    for artifact_id, spec in REPORTS.items():
        if spec["available_at"] > as_of:
            continue
        content_path = CASE_DIR / "source_docs" / spec["filename"]
        content = content_path.read_bytes()
        coverage = [(PASSABILITY.predicate, ENTITY, LOCATION)]
        observations_entry = CatalogEntry(
            artifact_id=artifact_id,
            source_id="ndrrmc-mirasol-sitrep",
            version_id=spec["version"],
            incident_id=INCIDENT_ID,
            available_at=spec["available_at"],
            source_class="ndrrmc_sitrep",
            size_bytes=len(content),
            sha256=hashlib.sha256(content).hexdigest(),
            coverage=tuple(coverage),
        )
        observations = extract_observations(observations_entry, content)
        coverage = sorted({(o.predicate, o.entity_id, o.location) for o in observations})
        entry = CatalogEntry(
            artifact_id=observations_entry.artifact_id,
            source_id=observations_entry.source_id,
            version_id=observations_entry.version_id,
            incident_id=observations_entry.incident_id,
            available_at=observations_entry.available_at,
            source_class=observations_entry.source_class,
            size_bytes=observations_entry.size_bytes,
            sha256=observations_entry.sha256,
            coverage=tuple(coverage),
        )
        catalog.append(entry)
        payloads[artifact_id] = (content, observations)
    return as_of, catalog, payloads


def preview_snapshot(snapshot_label: str) -> dict:
    """Expose the visible catalog and exact serialized byte cost to the UI."""
    from dataclasses import asdict

    from .replay import wire_bytes

    as_of, catalog, _ = _build_available(SNAPSHOTS[snapshot_label])
    ordered = sorted(catalog, key=lambda entry: (entry.available_at, entry.artifact_id))
    catalog_bytes = len(wire_bytes([asdict(entry) for entry in ordered]))
    return {
        "as_of": as_of,
        "catalog_bytes": catalog_bytes,
        "entries": [
            {"artifact_id": entry.artifact_id, "version_id": entry.version_id,
             "available_at": entry.available_at, "size_bytes": entry.size_bytes,
             "coverage": list(entry.coverage)}
            for entry in ordered
        ],
    }


def run_comparison(
    snapshot_label: str,
    byte_cap: int,
    policy_selection: str = "all",
) -> dict:
    """Replay a selected policy or all policies, then apply labels after selection."""
    artifact_id = SNAPSHOTS[snapshot_label]
    as_of, catalog, payloads = _build_available(artifact_id)
    annotations_path = CASE_DIR / "annotations_shared_window.json"
    annotations = json.loads(annotations_path.read_text(encoding="utf-8"))
    question_map = {question.question_id: question for question in QUESTIONS}
    policy_results: dict[str, dict] = {}
    if policy_selection == "all":
        selected_policies = POLICIES
    else:
        selected_policies = tuple(
            policy_type for policy_type in POLICIES if policy_type.name == policy_selection
        )
        if not selected_policies:
            raise ValueError(f"Unknown policy selection: {policy_selection}")

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    # Each click gets fresh stores; retries and concurrent sessions cannot reuse old evidence.
    with _RUN_LOCK:
        run_dir = DATA_DIR / uuid4().hex
        run_dir.mkdir(parents=True, exist_ok=False)
        for policy_type in selected_policies:
            store = DecisionStore(run_dir / f"{policy_type.name}.sqlite3")
            run = partial(
                ReconnectReplay(store, policy_type()).run_window,
                questions=list(QUESTIONS), catalog=catalog, payloads=payloads,
                at=as_of, byte_cap=int(byte_cap),
            )
            raw = run()
            from .cli import _summarize_policy
            policy_results[policy_type.name] = _summarize_policy(raw, question_map)

    # The shared-window labels are frozen specifically at SitRep #29's horizon.
    # Earlier snapshots remain descriptive until separately adjudicated.
    annotation_scores = (score_policies(policy_results, annotations)
                         if snapshot_label == "SitRep #29 (shared window)" else None)
    return {
        "snapshot": snapshot_label,
        "policy_selection": policy_selection,
        "as_of": as_of,
        "byte_cap": int(byte_cap),
        "catalog": [
            {"artifact_id": entry.artifact_id, "version_id": entry.version_id,
             "available_at": entry.available_at, "size_bytes": entry.size_bytes,
             "coverage": list(entry.coverage)}
            for entry in catalog
        ],
        "policies": policy_results,
        "annotation_scores": annotation_scores,
        "model_or_knowledge_base_used": False,
        "interpretation": (
            "Historical, deterministic replay of manually reviewed road rows. "
            "The byte cap counts the visible catalog, canonical request JSON, and transferred PDF bytes. "
            "It does not limit the Crisis RAG background sync or ordinary chat dashboard."
        ),
    }
