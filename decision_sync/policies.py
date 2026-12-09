"""Catalog-only update selection policies."""

from __future__ import annotations

import json
from itertools import combinations

from .contracts import CatalogEntry, Question


def matching_requirements(entry: CatalogEntry, questions: list[Question]) -> set[str]:
    hints = set(entry.coverage)
    result = set()
    for question in questions:
        for req in question.requirements:
            if (req.predicate, req.entity_id, req.location) in hints:
                result.add(req.requirement_id)
    return result


def _transfer_cost(entry: CatalogEntry, policy_name: str) -> int:
    request = json.dumps({"policy": policy_name, "action": "request", "ids": [entry.artifact_id]},
                         sort_keys=True, separators=(",", ":")).encode("utf-8")
    return entry.size_bytes + len(request)


class UpdatePolicy:
    name = "base"

    def choose(self, candidates: list[CatalogEntry], questions: list[Question], remaining: int) -> list[CatalogEntry]:
        raise NotImplementedError


class FreshnessFirst(UpdatePolicy):
    name = "freshness_first"

    def choose(self, candidates, questions, remaining):
        feasible = [entry for entry in candidates if _transfer_cost(entry, self.name) <= remaining]
        return [max(feasible, key=lambda e: (e.available_at, e.artifact_id))] if feasible else []


class SmallestAffordable(UpdatePolicy):
    """Control that chooses the smallest PDF, without evidence coverage."""

    name = "smallest_affordable"

    def choose(self, candidates, questions, remaining):
        feasible = [entry for entry in candidates
                    if _transfer_cost(entry, self.name) <= remaining]
        return [min(feasible, key=lambda e: (e.size_bytes, e.artifact_id))] if feasible else []


class AdaptiveSequential(UpdatePolicy):
    name = "adaptive_sequential"

    def choose(self, candidates, questions, remaining):
        feasible = [entry for entry in candidates
                    if _transfer_cost(entry, self.name) <= remaining
                    and matching_requirements(entry, questions)]
        if not feasible:
            return []
        return [max(feasible, key=lambda e: (
            len(matching_requirements(e, questions)) / max(1, _transfer_cost(e, self.name)),
            e.available_at, e.artifact_id,
        ))]


class FrozenEvidenceRanking(UpdatePolicy):
    """Evidence-aware ranking calculated once before the first transfer."""

    name = "frozen_evidence_ranking"

    def __init__(self):
        self.ranking_snapshot: list[str] | None = None

    def choose(self, candidates, questions, remaining):
        affordable = [entry for entry in candidates
                      if _transfer_cost(entry, self.name) <= remaining]
        if self.ranking_snapshot is None:
            ranked = sorted((entry for entry in affordable if matching_requirements(entry, questions)), key=lambda e: (
                -len(matching_requirements(e, questions))
                / max(1, _transfer_cost(e, AdaptiveSequential.name)),
                e.available_at, e.artifact_id,
            ))
            self.ranking_snapshot = [entry.artifact_id for entry in ranked]
        by_id = {entry.artifact_id: entry for entry in affordable}
        for artifact_id in self.ranking_snapshot:
            if artifact_id in by_id:
                return [by_id[artifact_id]]
        return []


class SinglesAndPairs(UpdatePolicy):
    name = "singles_and_pairs"
    shortlist_limit = 12

    def choose(self, candidates, questions, remaining):
        ranked = sorted((entry for entry in candidates if matching_requirements(entry, questions)), key=lambda e: (
            -len(matching_requirements(e, questions)) / max(1, _transfer_cost(e, self.name)),
            e.artifact_id,
        ))[:self.shortlist_limit]
        if not ranked:
            return []
        bundles = [(entry,) for entry in ranked]
        bundles.extend(combinations(ranked, 2))
        feasible = [bundle for bundle in bundles
                    if sum(_transfer_cost(e, self.name) for e in bundle) <= remaining]
        if not feasible:
            return []
        def score(bundle):
            covered = set().union(*(matching_requirements(e, questions) for e in bundle))
            completed = sum(
                bool(question.requirements)
                and {r.requirement_id for r in question.requirements}.issubset(covered)
                for question in questions
            )
            cost = sum(_transfer_cost(e, self.name) for e in bundle)
            # First maximize completed decisions per byte. If no bundle can
            # finish a question, prefer useful partial requirement coverage.
            partial_score = len(covered) / max(1, cost)
            return (completed / max(1, cost), completed, partial_score, len(covered), -cost,
                    tuple(e.artifact_id for e in bundle))
        best = max(feasible, key=score)
        return sorted(best, key=lambda e: e.artifact_id)

