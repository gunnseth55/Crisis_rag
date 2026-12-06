"""SQLite persistence for questions, immutable artifacts, and decisions."""

from __future__ import annotations

import hashlib
import json
import sqlite3
from contextlib import contextmanager
from dataclasses import asdict
from pathlib import Path

from .contracts import CatalogEntry, DecisionResult, Observation, Question


def _json(value) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


class DecisionStore:
    """Durable authority for research decision state and verified evidence."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    @contextmanager
    def _connect(self):
        db = sqlite3.connect(self.path)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def _initialize(self) -> None:
        with self._connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS questions (
                    question_id TEXT PRIMARY KEY,
                    incident_id TEXT NOT NULL,
                    submitted_at TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending',
                    payload TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS artifacts (
                    artifact_id TEXT PRIMARY KEY,
                    source_id TEXT NOT NULL,
                    version_id TEXT NOT NULL,
                    incident_id TEXT NOT NULL,
                    available_at TEXT NOT NULL,
                    source_class TEXT NOT NULL,
                    size_bytes INTEGER NOT NULL,
                    sha256 TEXT NOT NULL,
                    coverage TEXT NOT NULL,
                    content BLOB NOT NULL,
                    UNIQUE(source_id, version_id)
                );
                CREATE TABLE IF NOT EXISTS observations (
                    artifact_id TEXT NOT NULL REFERENCES artifacts(artifact_id),
                    ordinal INTEGER NOT NULL,
                    payload TEXT NOT NULL,
                    PRIMARY KEY(artifact_id, ordinal)
                );
                CREATE TABLE IF NOT EXISTS decisions (
                    question_id TEXT NOT NULL REFERENCES questions(question_id),
                    revision INTEGER NOT NULL,
                    as_of TEXT NOT NULL,
                    status TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    PRIMARY KEY(question_id, revision)
                );
            """)

    def save_question(self, question: Question) -> None:
        payload = asdict(question)
        with self._connect() as db:
            db.execute(
                "INSERT OR IGNORE INTO questions(question_id, incident_id, submitted_at, payload) VALUES(?,?,?,?)",
                (question.question_id, question.incident_id, question.submitted_at, _json(payload)),
            )

    def get_question(self, question_id: str) -> Question | None:
        with self._connect() as db:
            row = db.execute("SELECT payload FROM questions WHERE question_id=?", (question_id,)).fetchone()
        return self._question_from_json(row["payload"]) if row else None

    def questions(self, status: str | None = None) -> list[Question]:
        with self._connect() as db:
            if status:
                rows = db.execute("SELECT payload FROM questions WHERE status=? ORDER BY submitted_at, question_id", (status,)).fetchall()
            else:
                rows = db.execute("SELECT payload FROM questions ORDER BY submitted_at, question_id").fetchall()
        return [self._question_from_json(row["payload"]) for row in rows]

    @staticmethod
    def _question_from_json(raw: str) -> Question:
        from .contracts import Requirement
        value = json.loads(raw)
        value["requirements"] = tuple(Requirement(**{**item, "allowed_source_classes": tuple(item.get("allowed_source_classes", ()))}) for item in value["requirements"])
        return Question(**value)

    def commit_artifact(self, entry: CatalogEntry, content: bytes, observations: list[Observation]) -> bool:
        """Verify and atomically commit an artifact; return False if already stored."""
        digest = hashlib.sha256(content).hexdigest()
        if len(content) != entry.size_bytes:
            raise ValueError(f"artifact size mismatch: expected {entry.size_bytes}, received {len(content)}")
        if digest.lower() != entry.sha256.lower():
            raise ValueError("artifact SHA-256 mismatch")
        for item in observations:
            if item.artifact_id != entry.artifact_id or item.version_id != entry.version_id:
                raise ValueError("observation does not refer to the transferred artifact version")
        with self._connect() as db:
            exists = db.execute("SELECT 1 FROM artifacts WHERE artifact_id=?", (entry.artifact_id,)).fetchone()
            if exists:
                row = db.execute("SELECT sha256 FROM artifacts WHERE artifact_id=?", (entry.artifact_id,)).fetchone()
                if row["sha256"].lower() != digest.lower():
                    raise ValueError("artifact id was previously committed with different content")
                return False
            db.execute("""
                INSERT INTO artifacts(artifact_id,source_id,version_id,incident_id,available_at,source_class,
                                      size_bytes,sha256,coverage,content)
                VALUES(?,?,?,?,?,?,?,?,?,?)
            """, (entry.artifact_id, entry.source_id, entry.version_id, entry.incident_id,
                  entry.available_at, entry.source_class, entry.size_bytes, digest,
                  _json(entry.coverage), sqlite3.Binary(content)))
            for i, observation in enumerate(observations):
                db.execute("INSERT INTO observations(artifact_id,ordinal,payload) VALUES(?,?,?)",
                           (entry.artifact_id, i, _json(asdict(observation))))
        return True

    def evidence_snapshot(self) -> tuple[dict[str, CatalogEntry], list[Observation]]:
        with self._connect() as db:
            artifacts = db.execute("SELECT * FROM artifacts ORDER BY artifact_id").fetchall()
            observations = db.execute("SELECT payload FROM observations ORDER BY artifact_id, ordinal").fetchall()
        catalog = {row["artifact_id"]: CatalogEntry(
            artifact_id=row["artifact_id"], source_id=row["source_id"], version_id=row["version_id"],
            incident_id=row["incident_id"], available_at=row["available_at"], source_class=row["source_class"],
            size_bytes=row["size_bytes"], sha256=row["sha256"], coverage=tuple(tuple(x) for x in json.loads(row["coverage"])),
        ) for row in artifacts}
        return catalog, [Observation(**json.loads(row["payload"])) for row in observations]

    def record_decision(self, result: DecisionResult) -> None:
        with self._connect() as db:
            db.execute("""
                INSERT OR IGNORE INTO decisions(question_id,revision,as_of,status,payload)
                VALUES(?,?,?,?,?)
            """, (result.question_id, result.revision, result.as_of, result.status, _json(result.to_dict())))
            db.execute("UPDATE questions SET status=? WHERE question_id=?", (result.status, result.question_id))

    def next_revision(self, question_id: str) -> int:
        with self._connect() as db:
            row = db.execute("SELECT MAX(revision) AS n FROM decisions WHERE question_id=?", (question_id,)).fetchone()
        return (row["n"] if row["n"] is not None else -1) + 1

    def decisions(self, question_id: str) -> list[dict]:
        with self._connect() as db:
            rows = db.execute("SELECT payload FROM decisions WHERE question_id=? ORDER BY revision", (question_id,)).fetchall()
        return [json.loads(row["payload"]) for row in rows]

