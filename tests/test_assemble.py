import json
import shutil
import stat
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
        projects = json.loads(assemble.CATALOG.read_text("utf-8"))
        self.assertEqual(len({project["id"] for project in projects}), len(projects))
        for project in projects:
            self.assertRegex(project["sha256"], r"^[a-f0-9]{64}$")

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
