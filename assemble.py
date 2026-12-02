"""Verify and organize downloaded project ZIPs without running their contents."""

import argparse
import hashlib
import json
import re
import shutil
import stat
import sys
import time
from pathlib import Path, PureWindowsPath
from tempfile import TemporaryDirectory
from zipfile import BadZipFile, ZipFile


ROOT = Path(__file__).resolve().parent
CATALOG = ROOT / "catalog.json"
MAX_UNPACKED = 512 * 1024 * 1024
STAMP = ".workspace-import.json"


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def is_safe_path_component(name):
    return (
        isinstance(name, str)
        and name not in ("", ".", "..")
        and not name.endswith((" ", "."))
        and not PureWindowsPath(name).is_reserved()
        and not re.search(r'[/\\:*?"<>|\x00-\x1f]', name)
    )


def load_catalog(path):
    catalog = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(catalog, list) or not catalog:
        raise ValueError("Catalog must contain a non-empty list of projects")

    ids = {".git", STAMP}
    for index, project in enumerate(catalog, start=1):
        if not isinstance(project, dict):
            raise ValueError(f"Catalog project {index} must be an object")
        project_id = project.get("id")
        if not is_safe_path_component(project_id) or project_id.casefold() in ids:
            raise ValueError(f"Catalog project {index} has an invalid or duplicate id: {project_id!r}")
        ids.add(project_id.casefold())

        names = project.get("files")
        if not isinstance(names, list) or not names or not all(map(is_safe_path_component, names)):
            raise ValueError(f"Catalog project {project_id!r} must list one or more archive filenames")
        if len({name.casefold() for name in names}) != len(names):
            raise ValueError(f"Catalog project {project_id!r} has duplicate archive filenames")

        digest = project.get("sha256")
        if not isinstance(digest, str) or not re.fullmatch(r"[a-fA-F0-9]{64}", digest):
            raise ValueError(f"Catalog project {project_id!r} must specify a 64-digit hexadecimal SHA-256")
        project["sha256"] = digest.lower()
    return catalog


def members(archive):
    files = []
    seen = set()
    total = 0
    skipped = 0
    for info in archive.infolist():
        name = info.filename.removesuffix("/")
        parts = name.split("/")
        if info.orig_filename != info.filename or not all(map(is_safe_path_component, parts)):
            raise ValueError(f"Unsupported ZIP path {info.orig_filename!r}")
        if any(part.lower() in (".git", STAMP) for part in parts) or stat.S_ISLNK(info.external_attr >> 16):
            skipped += 1
            continue
        if info.is_dir():
            continue
        key = name.casefold()
        if key in seen:
            raise ValueError(f"Duplicate ZIP path {name!r}")
        seen.add(key)
        total += info.file_size
        if total > MAX_UNPACKED:
            raise ValueError("ZIP exceeds the 512 MiB expanded size limit")
        files.append((info, parts))
    for name in seen:
        for parent in PureWindowsPath(name).parents:
            if parent.as_posix() in seen:
                raise ValueError(f"ZIP path is both a file and directory: {parent.as_posix()!r}")
    return files, skipped


def select_inputs(folder, catalog):
    inputs = []
    for project in catalog:
        sources = [folder / name for name in project["files"] if (folder / name).is_file()]
        if not sources:
            raise ValueError(f"Missing {project['files'][0]} in {folder}")
        for source in sources:
            if sha256(source) != project["sha256"]:
                raise ValueError(f"SHA-256 differs for {source.name}; check its archive version")
        inputs.append((project, sources[0], len(sources) - 1))
    return inputs


def unpack(source, destination, project, check_only):
    with ZipFile(source) as archive:
        files, skipped = members(archive)
        if check_only:
            return len(files), skipped, "verified"

        target = destination / project["id"]
        expected = {"sha256": project["sha256"], "files": len(files), "skipped": skipped}
        if target.exists() or target.is_symlink():
            stamp = target / STAMP
            if not target.is_symlink() and stamp.is_file() and json.loads(stamp.read_text("utf-8")) == expected:
                return len(files), skipped, "already assembled"
            raise ValueError(f"An existing project would be overwritten: {target}")

        prefixes = {parts[0] for _, parts in files}
        strip_root = len(prefixes) == 1 and all(len(parts) > 1 for _, parts in files)
        with TemporaryDirectory(prefix=".unpack-", dir=destination) as temp:
            staged = Path(temp) / "project"
            staged.mkdir()
            for info, parts in files:
                output = staged.joinpath(*(parts[1:] if strip_root else parts))
                output.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(info) as stream, output.open("xb") as result:
                    shutil.copyfileobj(stream, result)
            (staged / STAMP).write_text(json.dumps(expected) + "\n", encoding="utf-8")
            for attempt in range(5):
                try:
                    staged.rename(target)
                    break
                except PermissionError as error:
                    if getattr(error, "winerror", None) not in (5, 32) or attempt == 4:
                        raise
                    time.sleep(0.3 * (attempt + 1))
        return len(files), skipped, "assembled"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archives", type=Path, required=True, help="folder containing the ZIP files")
    parser.add_argument("--catalog", type=Path, default=CATALOG, help="project catalog JSON (default: bundled catalog)")
    parser.add_argument("--output", type=Path, default=ROOT / "projects", help="local project folder")
    parser.add_argument("--check-only", action="store_true", help="verify hashes and paths without writing files")
    args = parser.parse_args()

    try:
        catalog = load_catalog(args.catalog)
        inputs = select_inputs(args.archives, catalog)
        if not args.check_only:
            args.output.mkdir(parents=True, exist_ok=True)
        for project, source, _ in inputs:
            count, skipped, status = unpack(source, args.output, project, args.check_only)
            note = f", {skipped} metadata or symlink entries omitted" if skipped else ""
            print(f"{project['id']}: {status}, {count} files{note}")
        duplicates = sum(count for _, _, count in inputs)
        print(f"{len(inputs)} projects, {duplicates} duplicate archives.")
    except (OSError, BadZipFile, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
