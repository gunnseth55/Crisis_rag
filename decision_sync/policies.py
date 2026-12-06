"""Catalog-only update selection policies."""

from __future__ import annotations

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


class UpdatePolicy:
    name = "base"

    def choose(self, candidates: list[CatalogEntry], questions: list[Question], remaining: int) -> list[CatalogEntry]:
        raise NotImplementedError


class FreshnessFirst(UpdatePolicy):
    name = "freshness_first"

    def choose(self, candidates, questions, remaining):
        feasible = [entry for entry in candidates if entry.size_bytes <= remaining]
        return [max(feasible, key=lambda e: (e.available_at, e.artifact_id))] if feasible else []


class AdaptiveSequential(UpdatePolicy):
    name = "adaptive_sequential"

    def choose(self, candidates, questions, remaining):
        feasible = [entry for entry in candidates if entry.size_bytes <= remaining]
        if not feasible:
            return []
        return [max(feasible, key=lambda e: (
            len(matching_requirements(e, questions)) / max(1, e.size_bytes),
            e.available_at, e.artifact_id,
        ))]


class SinglesAndPairs(UpdatePolicy):
    name = "singles_and_pairs"
    shortlist_limit = 12

    def choose(self, candidates, questions, remaining):
        ranked = sorted(candidates, key=lambda e: (
            -len(matching_requirements(e, questions)) / max(1, e.size_bytes),
            e.artifact_id,
        ))[:self.shortlist_limit]
        bundles = [(entry,) for entry in ranked]
        bundles.extend(combinations(ranked, 2))
        feasible = [bundle for bundle in bundles if sum(e.size_bytes for e in bundle) <= remaining]
        if not feasible:
            return []
        def score(bundle):
            covered = set().union(*(matching_requirements(e, questions) for e in bundle))
            cost = sum(e.size_bytes for e in bundle)
            return (len(covered) / max(1, cost), len(covered), -cost,
                    tuple(e.artifact_id for e in bundle))
        best = max(feasible, key=score)
        return sorted(best, key=lambda e: e.artifact_id)

