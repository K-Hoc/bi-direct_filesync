import contextlib
import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import synch_files


class SyncTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.source = self.root / "source folder"
        self.destination = self.root / "destination folder"
        self.source.mkdir()
        self.destination.mkdir()

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_sync_copies_nested_file_with_portable_path_characters(self):
        source_file = self.source / "nested folder" / "résumé.txt"
        source_file.parent.mkdir()
        source_file.write_text("portable", encoding="utf-8")

        synch_files.sync_dirs(self.source, self.destination)

        self.assertEqual(
            (self.destination / "nested folder" / "résumé.txt").read_text(
                encoding="utf-8"
            ),
            "portable",
        )

    def test_sync_skips_ignored_extensions(self):
        (self.source / "session.tmp").write_text("temporary", encoding="utf-8")

        synch_files.sync_dirs(self.source, self.destination)

        self.assertFalse((self.destination / "session.tmp").exists())

    def test_sync_does_not_replace_a_newer_destination_file(self):
        source_file = self.source / "file.txt"
        destination_file = self.destination / "file.txt"
        source_file.write_text("older", encoding="utf-8")
        destination_file.write_text("newer", encoding="utf-8")
        os.utime(source_file, (1_000_000_000, 1_000_000_000))
        os.utime(destination_file, (2_000_000_000, 2_000_000_000))

        synch_files.sync_dirs(self.source, self.destination)

        self.assertEqual(destination_file.read_text(encoding="utf-8"), "newer")

    def test_dry_run_does_not_copy_files(self):
        (self.source / "file.txt").write_text("content", encoding="utf-8")

        synch_files.sync_dirs(self.source, self.destination, dry_run=True)

        self.assertFalse((self.destination / "file.txt").exists())

    def test_delete_extra_files_removes_only_entries_absent_from_reference(self):
        (self.source / "kept.txt").write_text("keep", encoding="utf-8")
        (self.destination / "kept.txt").write_text("keep", encoding="utf-8")
        extra_dir = self.destination / "extra"
        extra_dir.mkdir()
        (extra_dir / "file.txt").write_text("remove", encoding="utf-8")

        synch_files.delete_extra_files(self.source, self.destination)

        self.assertTrue((self.destination / "kept.txt").exists())
        self.assertFalse(extra_dir.exists())

    def test_destination_reference_mirror_targets_source_for_deletion(self):
        with mock.patch.object(synch_files, "configure_logging"), mock.patch.object(
            synch_files, "sync_dirs"
        ) as sync_dirs, mock.patch.object(
            synch_files, "delete_extra_files"
        ) as delete_extra_files:
            result = synch_files.main(
                [
                    "--src",
                    str(self.source),
                    "--dst",
                    str(self.destination),
                    "--reference",
                    "destination",
                    "--mirror",
                ]
            )

        self.assertEqual(result, 0)
        sync_dirs.assert_called_once_with(self.destination, self.source, dry_run=False)
        delete_extra_files.assert_called_once_with(
            self.destination, self.source, dry_run=False
        )

    def test_mirror_requires_a_reference_directory(self):
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as error:
                synch_files.main(
                    [
                        "--src",
                        str(self.source),
                        "--dst",
                        str(self.destination),
                        "--mirror",
                    ]
                )

        self.assertEqual(error.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
