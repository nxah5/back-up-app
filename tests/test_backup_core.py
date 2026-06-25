import json
import os
import tempfile
import unittest
from xml.etree import ElementTree as ET
from pathlib import Path
from unittest.mock import patch

import backup_core
from backup_core import XXHash64Hasher, available_algorithms, run_backup, run_backup_queue


class BackupCoreTests(unittest.TestCase):
    def test_algorithms_include_requested_models(self) -> None:
        algorithms = available_algorithms()
        self.assertIn("MD5", algorithms)
        self.assertIn("xxHash64", algorithms)
        self.assertIn("SHA-256", algorithms)
        self.assertIn("BLAKE2b", algorithms)

    def test_xxhash64_known_vectors_and_streaming(self) -> None:
        empty = XXHash64Hasher()
        self.assertEqual(empty.hexdigest(), "ef46db3751d8e999")

        whole = XXHash64Hasher()
        whole.update(b"hello")
        self.assertEqual(whole.hexdigest(), "26c7827d889f6da3")

        streamed = XXHash64Hasher()
        streamed.update(b"he")
        streamed.update(b"llo")
        self.assertEqual(streamed.hexdigest(), whole.hexdigest())

    def test_run_backup_copies_tree_and_writes_reports(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            source = workspace / "source"
            destination = workspace / "backup"

            (source / "nested").mkdir(parents=True)
            (source / "nested" / "alpha.txt").write_text("alpha\n", encoding="utf-8")
            (source / "root.bin").write_bytes(b"\x00\x01\x02")
            (source / "empty.txt").write_bytes(b"")

            events = []
            report = run_backup(source, destination, "MD5", event_callback=events.append)

            self.assertEqual(report.status, "completed")
            self.assertEqual(report.files_total, 3)
            self.assertEqual(report.files_verified, 3)
            self.assertEqual(report.files_mismatch, 0)
            self.assertEqual(report.files_error, 0)

            copied_root = destination / "source"
            self.assertEqual((copied_root / "nested" / "alpha.txt").read_text(encoding="utf-8"), "alpha\n")
            self.assertEqual((copied_root / "root.bin").read_bytes(), b"\x00\x01\x02")
            self.assertTrue((copied_root / "empty.txt").exists())

            html_report = Path(report.report_html_path)
            json_report = Path(report.report_json_path)
            csv_report = Path(report.report_csv_path)
            mhl_report = Path(report.report_mhl_path)
            self.assertTrue(html_report.exists())
            self.assertTrue(json_report.exists())
            self.assertTrue(csv_report.exists())
            self.assertTrue(mhl_report.exists())

            payload = json.loads(json_report.read_text(encoding="utf-8"))
            self.assertEqual(payload["status"], "completed")
            self.assertEqual(len(payload["results"]), 3)
            for result in payload["results"]:
                self.assertEqual(result["source_size"], result["destination_size"])
                self.assertTrue(result["size_match"])
                self.assertTrue(result["hash_match"])
            self.assertTrue(any(event.get("type") == "done" for event in events))
            self.assertIn("relative_path", csv_report.read_text(encoding="utf-8-sig"))
            self.assertEqual(ET.parse(mhl_report).getroot().tag, "mhl")

    def test_backup_queue_runs_multiple_destinations(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            source = workspace / "source"
            destination_a = workspace / "backup-a"
            destination_b = workspace / "backup-b"
            source.mkdir()
            (source / "clip.mov").write_bytes(b"video")

            events = []
            reports = run_backup_queue(source, [destination_a, destination_b], "SHA-256", event_callback=events.append)

            self.assertEqual(len(reports), 2)
            self.assertTrue((destination_a / "source" / "clip.mov").exists())
            self.assertTrue((destination_b / "source" / "clip.mov").exists())
            self.assertTrue(any(event.get("type") == "queue_done" for event in events))

    def test_special_symlink_is_reported_as_skipped(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            source = workspace / "source"
            destination = workspace / "backup"
            source.mkdir()
            (source / "real.txt").write_text("real", encoding="utf-8")
            link_path = source / "linked.txt"
            try:
                os.symlink(source / "real.txt", link_path)
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"symlink unavailable: {exc}")

            report = run_backup(source, destination, "SHA-256")

            skipped = [result for result in report.results if result.kind == "symlink"]
            self.assertEqual(len(skipped), 1)
            self.assertEqual(skipped[0].status, "skipped")
            self.assertEqual(report.special_items_total, 1)

    def test_size_mismatch_fails_verification(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            source = workspace / "source"
            destination = workspace / "backup"
            source.mkdir()
            (source / "data.txt").write_bytes(b"abcdef")

            def broken_copy(source_path: Path, destination_path: Path, run_id: str, progress, cancel_checker) -> Path:
                destination_path.parent.mkdir(parents=True, exist_ok=True)
                temp_path = destination_path.with_name(f".{destination_path.name}.{run_id}.part")
                temp_path.write_bytes(source_path.read_bytes()[:3])
                progress(3)
                return temp_path

            with patch.object(backup_core, "_copy_to_temp", broken_copy):
                report = run_backup(source, destination, "SHA-256")

            self.assertEqual(report.status, "completed_with_errors")
            self.assertEqual(report.files_verified, 0)
            self.assertEqual(report.files_mismatch, 1)
            self.assertEqual(report.results[0].source_size, 6)
            self.assertEqual(report.results[0].destination_size, 3)
            self.assertFalse(report.results[0].size_match)
            self.assertFalse(report.results[0].hash_match)

    def test_cancelled_file_is_reported(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            source = workspace / "source"
            destination = workspace / "backup"
            source.mkdir()
            (source / "large.txt").write_bytes(b"x" * 4096)

            seen_file = False

            def collect(event: dict) -> None:
                nonlocal seen_file
                if event.get("type") == "file_start":
                    seen_file = True

            report = run_backup(source, destination, "SHA-256", event_callback=collect, cancel_checker=lambda: seen_file)

            self.assertEqual(report.status, "cancelled")
            self.assertEqual(len(report.results), 1)
            self.assertEqual(report.results[0].status, "cancelled")
            self.assertTrue(Path(report.report_json_path).exists())


if __name__ == "__main__":
    unittest.main()
