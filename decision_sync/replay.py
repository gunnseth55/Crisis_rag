"""Deterministic reconnection window and canonical byte accounting."""

from __future__ import annotations

import json
from dataclasses import asdict
from dataclasses import replace

from .contracts import CatalogEntry, Observation, Question, ReplayEvent, timestamp, utc_datetime
from .evidence import evaluate_question
from .policies import (
    AdaptiveSequential,
    FreshnessFirst,
    FrozenEvidenceRanking,
    SinglesAndPairs,
    SmallestAffordable,
    UpdatePolicy,
)
from .store import DecisionStore


POLICIES = (FreshnessFirst, SmallestAffordable, AdaptiveSequential,
            FrozenEvidenceRanking, SinglesAndPairs)


def wire_bytes(value) -> bytes:
    """Canonical UTF-8 JSON representation used by simulator byte accounting."""
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


class ReconnectReplay:
    def __init__(self, store: DecisionStore, policy: UpdatePolicy):
        self.store = store
        self.policy = policy
        self.events: list[ReplayEvent] = []

    def run_window(
        self,
        questions: list[Question],
        catalog: list[CatalogEntry],
        payloads: dict[str, tuple[bytes, list[Observation]]],
        at: str,
        byte_cap: int,
    ) -> dict:
        now = utc_datetime(at)
        visible = sorted((e for e in catalog if utc_datetime(e.available_at) <= now),
                         key=lambda e: (e.available_at, e.artifact_id))
        catalog_wire = wire_bytes([asdict(e) for e in visible])
        catalog_cost = len(catalog_wire)
        catalog_fits = catalog_cost <= byte_cap
        used = catalog_cost if catalog_fits else 0
        self.events = [ReplayEvent(
            at, "catalog_received" if catalog_fits else "catalog_rejected",
            questions[0].incident_id if questions else "", self.policy.name,
            bytes_delta=used,
            details={"entries": len(visible), "catalog_bytes": catalog_cost,
                     **({} if catalog_fits else {"reason": "catalog_exceeds_budget"})},
        )]
        for question in questions:
            self.store.save_question(question)
            current_catalog, current_observations = self.store.evidence_snapshot()
            result = evaluate_question(question, current_observations, current_catalog, at,
                                       self.store.next_revision(question.question_id))
            self.store.record_decision(result)

        if not catalog_fits:
            return {"policy": self.policy.name, "bytes_used": used, "byte_cap": byte_cap,
                    "stopping_reason": "catalog_exceeds_budget",
                    "decisions": {q.question_id: self.store.decisions(q.question_id) for q in questions},
                    "events": [asdict(event) for event in self.events]}

        remaining_catalog = [e for e in visible if e.artifact_id not in self.store.evidence_snapshot()[0]]
        stop_reason = "no_feasible_update"
        selection_round = 0
        while remaining_catalog:
            unresolved = []
            for question in questions:
                latest = self.store.decisions(question.question_id)[-1]
                if latest["status"] != "pending":
                    continue
                unmet_ids = {item["requirement_id"] for item in latest["requirements"]
                             if item["reason"] != "satisfied"}
                # The reduced view is only a policy-planning hint. Keep the
                # original question for every authoritative reassessment so a
                # partial update cannot turn a multi-requirement question into
                # an answered one.
                planning_question = replace(question, requirements=tuple(
                    requirement for requirement in question.requirements
                    if requirement.requirement_id in unmet_ids
                ))
                unresolved.append((question, planning_question))
            if not unresolved:
                stop_reason = "all_questions_resolved"
                break
            # Request body is included before selecting; candidates must leave
            # room for the canonical request and artifact transfer.
            request_overhead = len(wire_bytes({"policy": self.policy.name, "action": "request", "ids": []}))
            planning_questions = [planning for _, planning in unresolved]
            incidents = {q.incident_id for q in planning_questions}
            candidates = [e for e in remaining_catalog
                          if e.incident_id in incidents and e.size_bytes + request_overhead <= byte_cap - used]
            chosen = self.policy.choose(candidates, planning_questions, byte_cap - used)
            if not chosen:
                stop_reason = "no_feasible_update"
                break
            selection_round += 1
            self.events.append(ReplayEvent(
                at, "policy_selected", ",".join(sorted(incidents)), self.policy.name,
                details={
                    "round": selection_round,
                    "pending_question_ids": sorted(question.question_id for question, _ in unresolved),
                    "unmet_requirement_ids": sorted({
                        requirement.requirement_id
                        for planning_question in planning_questions
                        for requirement in planning_question.requirements
                    }),
                    "candidate_artifact_ids": sorted(entry.artifact_id for entry in candidates),
                    "selected_artifact_ids": [entry.artifact_id for entry in chosen],
                    **({"frozen_ranking": list(self.policy.ranking_snapshot)}
                       if getattr(self.policy, "ranking_snapshot", None) is not None else {}),
                },
            ))
            for position, entry in enumerate(chosen):
                request = wire_bytes({"policy": self.policy.name, "action": "request", "ids": [entry.artifact_id]})
                body, observations = payloads[entry.artifact_id]
                cost = len(request) + len(body)
                if cost > byte_cap - used:
                    stop_reason = "budget_guard"
                    continue
                used += cost
                self.events.append(ReplayEvent(at, "artifact_transferred", entry.incident_id, self.policy.name,
                    artifact_id=entry.artifact_id, bytes_delta=cost,
                    details={"request_bytes": len(request), "artifact_bytes": len(body)}))
                self.store.commit_artifact(entry, body, observations)
                remaining_catalog.remove(entry)
                cat, obs = self.store.evidence_snapshot()
                for question, _ in unresolved:
                    result = evaluate_question(question, obs, cat, at, self.store.next_revision(question.question_id))
                    self.store.record_decision(result)
                    if result.status == "answered":
                        self.events.append(ReplayEvent(at, "question_recovered", question.incident_id,
                            self.policy.name, question_id=question.question_id, artifact_id=entry.artifact_id,
                            details={"revision": result.revision}))
                still_pending = [q for q, _ in unresolved
                                 if self.store.decisions(q.question_id)[-1]["status"] == "pending"]
                if not still_pending and position + 1 < len(chosen):
                    for unused in chosen[position + 1:]:
                        self.events.append(ReplayEvent(at, "bundle_item_cancelled", unused.incident_id,
                            self.policy.name, artifact_id=unused.artifact_id,
                            details={"reason": "questions_resolved_after_prior_transfer"}))
                    stop_reason = "all_questions_resolved"
                    break
            # Policies that select a bundle are still verified and reassessed
            # after each file; return to policy selection on the next pass.

        return {"policy": self.policy.name, "bytes_used": used, "byte_cap": byte_cap,
                "stopping_reason": stop_reason,
                "decisions": {q.question_id: self.store.decisions(q.question_id) for q in questions},
                "events": [asdict(e) for e in self.events]}

