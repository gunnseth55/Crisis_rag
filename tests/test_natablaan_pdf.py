import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import fitz

from decision_sync import natablaan


class NatablaanPdfTest(unittest.TestCase):
    def test_replay_finds_and_cites_reopening_but_defers_stale_passability(self):
        with tempfile.TemporaryDirectory() as temporary_dir:
            with patch.object(natablaan, "DATA_DIR", Path(temporary_dir)):
                result = natablaan.run_comparison("SitRep #29 (shared window)", 3_500_000)

        for policy, score in result["annotation_scores"].items():
            with self.subTest(policy=policy):
                reopening, passability = score["results"]
                self.assertEqual(reopening["observed_answer_values"], ["2025-09-23 07:00 PHT"])
                self.assertTrue(reopening["minimum_citation_correct"])
                self.assertEqual(passability["actual_status"], "pending")

    def test_inspected_identifier_is_pending_when_its_observation_is_stale(self):
        result = natablaan.run_inspected_question(
            "SitRep #29 (shared window)",
            natablaan.ENTITY,
            "Natablaan",
        )

        decision = result["decision"]
        self.assertEqual(decision["status"], "pending")
        self.assertEqual(decision["requirements"][0]["reason"], "stale")
        self.assertEqual(decision["citations"], ())

    def test_inspected_route_name_ambiguity_becomes_pending_decision(self):
        result = natablaan.run_inspected_question(
            "SitRep #29 (shared window)",
            "Sta. Lucia\u2013Salcedo Road",
            "Natablaan",
        )

        decision = result["decision"]
        self.assertEqual(decision["status"], "pending")
        self.assertEqual(decision["requirements"][0]["reason"], "ambiguous_rows")
        self.assertEqual(decision["citations"], ())
        self.assertEqual([row["page_number"] for row in result["candidate_rows"]], [121, 121])
        self.assertEqual(
            [row["status_text"] for row in result["candidate_rows"]],
            [
                "NPATV - NOT PASSABLE ALL TYPES VEHICLES",
                "PATV - PASSABLE ALL TYPES VEHICLES",
            ],
        )

    def test_citation_tracks_row_when_pdf_page_moves(self):
        artifact_id = natablaan.SNAPSHOTS["SitRep #17"]
        _, catalog, payloads = natablaan._build_available(artifact_id)
        entry = next(item for item in catalog if item.artifact_id == artifact_id)
        content, _ = payloads[artifact_id]

        with fitz.open(stream=content, filetype="pdf") as original, fitz.open() as moved:
            moved.new_page()
            moved.insert_pdf(original, from_page=71, to_page=71)
            observations = natablaan.extract_observations(
                entry,
                moved.tobytes(),
                road_identifier=natablaan.ENTITY,
                locality="Natablaan",
            )

        reopening = next(item for item in observations if item.predicate == "reported_reopening_time")
        self.assertIn("Page 69/230 (PDF p. 2)", reopening.source_locator)

    def test_no_matching_target_row_returns_no_observations(self):
        artifact_id = natablaan.SNAPSHOTS["SitRep #17"]
        _, catalog, payloads = natablaan._build_available(artifact_id)
        entry = next(item for item in catalog if item.artifact_id == artifact_id)
        content, _ = payloads[artifact_id]

        observations = natablaan.extract_observations(
            entry,
            content,
            road_identifier="NO-SUCH-ROAD",
            locality="Natablaan",
        )

        self.assertEqual(observations, [])

    def test_multiple_matching_rows_return_no_evidence_and_log_ambiguity(self):
        artifact_id = natablaan.SNAPSHOTS["SitRep #17"]
        _, catalog, payloads = natablaan._build_available(artifact_id)
        entry = next(item for item in catalog if item.artifact_id == artifact_id)
        content, _ = payloads[artifact_id]

        with fitz.open(stream=content, filetype="pdf") as original, fitz.open() as duplicated:
            duplicated.insert_pdf(original, from_page=71, to_page=71)
            duplicated.insert_pdf(original, from_page=71, to_page=71)
            with self.assertLogs("decision_sync.natablaan", level="WARNING") as captured:
                natablaan.extract_observations(
                    entry,
                    duplicated.tobytes(),
                    road_identifier="Sta. Lucia\u2013Salcedo Road",
                    locality="Natablaan",
                )
            self.assertIn("returning no evidence", captured.output[0])

    def test_sitrep_29_duplicate_natablaan_rows_are_left_unresolved(self):
        artifact_id = natablaan.SNAPSHOTS["SitRep #29 (shared window)"]
        _, catalog, payloads = natablaan._build_available(artifact_id)
        entry = next(item for item in catalog if item.artifact_id == artifact_id)
        content, _ = payloads[artifact_id]

        with self.assertLogs("decision_sync.natablaan", level="WARNING") as captured:
            observations = natablaan.extract_observations(
                entry,
                content,
                road_identifier="Sta. Lucia\u2013Salcedo Road",
                locality="Natablaan",
            )

        self.assertEqual(observations, [])
        self.assertIn("PDF pages 121, 121", captured.output[0])
