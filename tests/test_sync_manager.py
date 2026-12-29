import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from sync import sync_manager


class SyncManagerTest(unittest.TestCase):
    def test_failed_ingestion_is_retried_before_marking_source_unchanged(self):
        source = "road_report"
        download = b"Updated road observation"
        original = b"Previous road observation"
        vector = [0.1] * sync_manager.EMBEDDING_DIM

        for failure in ("empty text", "empty chunks", "invalid embeddings"):
            with self.subTest(failure=failure), tempfile.TemporaryDirectory() as tempdir:
                root = Path(tempdir)
                kb_dir = root / "kb"
                kb_dir.mkdir()
                kb_file = kb_dir / f"{source}.txt"
                kb_file.write_bytes(original)
                sources_path = root / "sources.json"
                url = "https://example.org/roads.txt"
                sources_path.write_text(json.dumps({source: {"url": url, "filename": kb_file.name}}))
                manifest_path = root / "manifest.json"
                previous_manifest = {source: {"checksum": sync_manager.sha256_of_bytes(original)}}
                manifest_path.write_text(json.dumps(previous_manifest))
                manager = sync_manager.SyncManager(sources_path, manifest_path, kb_dir)

                with (
                    patch.object(sync_manager, "is_online", return_value=True),
                    patch.object(sync_manager, "download", return_value=download) as fetch,
                    patch.object(sync_manager, "VectorStore") as store_class,
                    patch.object(sync_manager, "Embedder") as embedder_class,
                    patch.object(sync_manager, "extract_text_from_files", wraps=sync_manager.extract_text_from_files) as extract,
                    patch.object(sync_manager, "chunk_document", wraps=sync_manager.chunk_document) as chunk,
                ):
                    embed = embedder_class.return_value.embed_batch
                    embed.return_value = [vector]
                    if failure == "empty text":
                        extract.return_value = " \n"
                    elif failure == "empty chunks":
                        chunk.return_value = []
                    else:
                        embed.return_value = [[]]

                    result = manager.check_and_sync_once()
                    self.assertEqual(result["failed"], [source])
                    self.assertEqual(result["updated"], [])
                    self.assertEqual(json.loads(manifest_path.read_text()), previous_manifest)
                    self.assertEqual(kb_file.read_bytes(), original)
                    store_class.assert_not_called()

                    extract.reset_mock(return_value=True)
                    chunk.reset_mock(return_value=True)
                    embed.return_value = [vector]
                    self.assertEqual(manager.check_and_sync_once()["updated"], [source])
                    self.assertEqual(kb_file.read_bytes(), download)
                    self.assertEqual(
                        json.loads(manifest_path.read_text())[source]["checksum"],
                        sync_manager.sha256_of_bytes(download),
                    )
                    store = store_class.return_value
                    store.delete_source.assert_called_once_with(source)
                    store.add_chunks.assert_called_once()
                    self.assertEqual(manager.check_and_sync_once()["unchanged"], [source])
                    store.add_chunks.assert_called_once()
                    self.assertEqual(fetch.call_count, 3)
