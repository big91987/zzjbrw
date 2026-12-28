#!/usr/bin/env python3
"""Archive the editable game and its asset sources, without engine caches or test captures."""

import argparse
import hashlib
import os
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
FILES = (
    "README.md",
    "build.sh",
    "index.html",
    "红狼历险记.html",
    "godot/project.godot",
    "godot/export_presets.cfg",
    "godot/README.md",
    "godot/shots/.gdignore",
)
FOLDERS = (
    "src",
    "v3d",
    "v4d",
    "docs",
    "tools",
    "godot/addons",
    "godot/assets",
    "godot/scenes",
    "godot/scripts",
    "godot/shaders",
    "godot/tests",
    "godot/tools",
)


def sources():
    for name in FILES:
        yield ROOT / name
    for name in FOLDERS:
        folder = ROOT / name
        if not folder.is_dir():
            raise FileNotFoundError(folder)
        for directory, dirs, files in os.walk(folder):
            dirs[:] = sorted(
                d for d in dirs if d != "__pycache__" and not d.startswith(".")
            )
            for filename in sorted(files):
                if filename.startswith(".") and filename != ".gdignore":
                    continue
                path = Path(directory, filename)
                if path.is_symlink():
                    raise ValueError(f"Unresolved link in game sources: {path}")
                if path.suffix not in (".pyc", ".tmp", ".bak"):
                    yield path


def archive(output):
    if output.suffix != ".zip":
        raise ValueError("Choose a .zip file")
    if any(ROOT / folder in output.parents for folder in FOLDERS):
        raise ValueError("Keep the source archive outside the source directories")
    checksum = output.with_suffix(".zip.sha256")
    for path in (output, checksum):
        if path.exists():
            raise FileExistsError(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as work:
        package = Path(work, output.name)
        with ZipFile(package, "x") as bundle:
            for path in sources():
                entry = ZipInfo("RedWolf/" + path.relative_to(ROOT).as_posix())
                entry.create_system = 3
                entry.external_attr = (
                    0o100755 if path.stat().st_mode & 0o111 else 0o100644
                ) << 16
                # These formats gain little from an extra compression pass.
                if path.suffix not in (".jpg", ".png", ".ogg", ".otf", ".ttf"):
                    entry.compress_type = ZIP_DEFLATED
                with path.open("rb") as src, bundle.open(entry, "w") as dest:
                    shutil.copyfileobj(src, dest, 1024 * 1024)
        with ZipFile(package) as bundle:
            failed = bundle.testzip()
            if failed:
                raise ValueError(f"Bad archive member: {failed}")
            print(f"{len(bundle.infolist())} files, {package.stat().st_size:,} bytes")
        digest = hashlib.sha256()
        with package.open("rb") as data:
            for block in iter(lambda: data.read(1024 * 1024), b""):
                digest.update(block)
        line = f"{digest.hexdigest()}  {output.name}\n"
        proof = Path(work, checksum.name)
        proof.write_text(line, encoding="utf-8")
        os.link(package, output)
        os.link(proof, checksum)
        print(line, end="")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "output", type=Path, help="New source ZIP, normally in versions/"
    )
    archive(parser.parse_args().output.expanduser().resolve())
