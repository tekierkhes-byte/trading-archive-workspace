import json
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile, ZipInfo

import assemble


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.folder = Path(directory.name)
        self.source = self.folder / "sample.zip"
        self.project = {"id": "sample", "files": ["sample.zip", "copy.zip"]}

    def test_catalog_has_unique_ids_and_complete_hashes(self):
        projects = assemble.load_catalog(assemble.CATALOG)
        self.assertEqual(len({project["id"] for project in projects}), len(projects))
        for project in projects:
            self.assertRegex(project["sha256"], r"^[a-f0-9]{64}$")

    def test_custom_catalog_verifies_and_imports_from_the_command_line(self):
        with ZipFile(self.source, "w") as archive:
            archive.writestr("sample/README.md", "example")
        self.project["sha256"] = assemble.sha256(self.source).upper()
        catalog = self.folder / "custom.json"
        catalog.write_text(json.dumps([self.project]), encoding="utf-8")
        output = self.folder / "output"
        command = [
            sys.executable, str(assemble.ROOT / "assemble.py"),
            "--archives", str(self.folder), "--catalog", str(catalog), "--output", str(output),
        ]
        subprocess.run([*command, "--check-only"], check=True, capture_output=True)
        self.assertFalse(output.exists())
        subprocess.run(command, check=True, capture_output=True)
        self.assertEqual((output / "sample" / "README.md").read_text("utf-8"), "example")

    def test_custom_catalog_rejects_invalid_or_conflicting_entries(self):
        catalog = self.folder / "custom.json"
        project = {**self.project, "sha256": "0" * 64}
        cases = [
            ([{**project, "id": "../outside"}], "invalid or duplicate id"),
            ([{**project, "id": "CON"}], "invalid or duplicate id"),
            ([{**project, "files": ["../outside.zip"]}], "archive filenames"),
            ([{**project, "files": ["C:\\outside.zip"]}], "archive filenames"),
            ([{**project, "files": []}], "archive filenames"),
            ([{**project, "sha256": "bad"}], "SHA-256"),
            ([project, {**project, "id": "SAMPLE"}], "invalid or duplicate id"),
        ]
        for data, expected in cases:
            with self.subTest(data=data):
                catalog.write_text(json.dumps(data), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, expected):
                    assemble.load_catalog(catalog)

    def test_checks_duplicates_and_unpacks_once(self):
        link = ZipInfo("sample/link")
        link.create_system = 3
        link.external_attr = (stat.S_IFLNK | 0o777) << 16
        with ZipFile(self.source, "w") as archive:
            archive.writestr("sample/README.md", "example")
            archive.writestr(link, "../../outside")
            archive.writestr("sample/.git/config", "ignore this")
        self.project["sha256"] = assemble.sha256(self.source)
        shutil.copyfile(self.source, self.folder / "copy.zip")
        self.assertEqual(assemble.select_inputs(self.folder, [self.project])[0][2], 1)
        self.assertEqual(assemble.unpack(self.source, self.folder, self.project, True), (1, 2, "verified"))
        self.assertFalse((self.folder / "sample").exists())
        self.assertEqual(assemble.unpack(self.source, self.folder, self.project, False), (1, 2, "assembled"))
        self.assertEqual((self.folder / "sample" / "README.md").read_text(), "example")
        self.assertFalse((self.folder / "sample" / "link").exists())
        self.assertEqual(assemble.unpack(self.source, self.folder, self.project, False)[2], "already assembled")
        (self.folder / "copy.zip").write_bytes(b"changed copy")
        with self.assertRaisesRegex(ValueError, "SHA-256 differs"):
            assemble.select_inputs(self.folder, [self.project])

    def test_rejects_paths_that_could_escape_or_overwrite(self):
        for entries in (("../outside.txt",), ("C:/outside.txt",), ("sample/one", "sample/ONE"),
                        ("sample/one", "sample/one/file.txt"), ("sample/NUL.txt",)):
            with self.subTest(entries=entries):
                with ZipFile(self.source, "w") as archive:
                    for entry in entries:
                        archive.writestr(entry, "example")
                with self.assertRaises(ValueError):
                    assemble.unpack(self.source, self.folder, self.project, False)
                self.assertFalse((self.folder / "sample").exists())
