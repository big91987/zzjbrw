#!/usr/bin/env python3
"""Prepare an isolated Mac editor and, optionally, the release template.

Godot 4.7.0 can lose the 3D pass on Metal when uploading a busy world.
See godotengine/godot#120589. The project copy never replaces /Applications.
"""

import argparse
import hashlib
import os
import plistlib
import re
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

VERSION = "4.7.2"
ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / ".runtime" / VERSION
EDITOR = FOLDER / "Godot.app"
EXE = EDITOR / "Contents/MacOS/Godot"
TEMPLATE = FOLDER / "macos.zip"
METAL_LOADING_KEY = "GODOT_MTL_SHADER_LOAD_STRATEGY"

# Also verify the extracted platform archive when the full download is gone.
MAC_TEMPLATE_HASH = "0310a772b1acf3a63acc74a2a44352bb3a20cb3bee4a8112cc124e6f078dbef2109629f07b87e561a0a87966ee15d595fbc9dc9d2a6b49bd38aa7f9278f62c27"

# https://github.com/godotengine/godot-builds/releases/download/4.7.2-stable/SHA512-SUMS.txt
EDITOR_HASH = "38aa16e5bba2083941fc5b3e54be0089bd4cc35e32415f5b9fd9a8a6a7b9818255d44532ea8ef94b5aef56c4b407c2d634fa4f657e4ebe681ebbf59b7bac69ca"
TEMPLATES_HASH = "ca4d71c4d7b81dfc15d1a98baa07534aa95b03fdda78a0075b06672e1648d2e5f40980c9adc28d23e1b92e732ee7bf3461997aa804af74ec2fcd7a93ccb84079"


def verify(archive, expected):
    digest = hashlib.sha512()
    with archive.open("rb") as stream:
        for chunk in iter(lambda: stream.read(2**20), b""):
            digest.update(chunk)
    if digest.hexdigest() != expected:
        raise ValueError(f"Unexpected Godot archive checksum at {archive}")


def package(cache, slug, platform, expected):
    name = f"Godot_v{VERSION}-stable_{slug}"
    cache.mkdir(parents=True, exist_ok=True)
    archive = cache / name
    if not archive.exists():
        url = f"https://downloads.godotengine.org/?version={VERSION}&flavor=stable&slug={slug}&platform={platform}"
        print(f"Fetching {name}", flush=True)
        with TemporaryDirectory(dir=cache) as job:
            partial = Path(job) / name
            subprocess.run(
                [
                    "/usr/bin/curl",
                    "--proto",
                    "=https",
                    "--proto-redir",
                    "=https",
                    "-fLSs",
                    "--retry",
                    "3",
                    "--limit-rate",
                    "3m",
                    "--connect-timeout",
                    "15",
                    "--max-time",
                    "1800",
                    url,
                    "-o",
                    str(partial),
                ],
                check=True,
            )
            verify(partial, expected)
            os.replace(partial, archive)
    else:
        verify(archive, expected)
    return archive


def prepare(cache, templates=False):
    if sys.platform != "darwin":
        raise RuntimeError(
            "This setup is for a Mac. On other systems use the matching Godot editor."
        )
    FOLDER.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=FOLDER) as job:
        here = Path(job)
        if not EDITOR.is_dir():
            source = package(
                cache, "macos.universal.zip", "macos.universal", EDITOR_HASH
            )
            subprocess.run(["/usr/bin/ditto", "-xk", source, here], check=True)
            incoming = here / "Godot.app"
            subprocess.run(
                ["/usr/bin/codesign", "--verify", "--deep", "--strict", incoming],
                check=True,
            )
            incoming.rename(EDITOR)
        version = subprocess.check_output(
            [EXE, "--headless", "--version"], text=True
        ).strip()
        if not version.startswith(f"{VERSION}.stable.official."):
            raise RuntimeError("Unexpected editor: " + version)
        print(version, EXE, flush=True)
        if templates:
            if not TEMPLATE.exists():
                source = package(
                    cache, "export_templates.tpz", "templates", TEMPLATES_HASH
                )
                with (
                    ZipFile(source) as bundle,
                    bundle.open("templates/macos.zip") as data,
                    (here / "macos.zip").open("wb") as dest,
                ):
                    shutil.copyfileobj(data, dest)
                (here / "macos.zip").rename(TEMPLATE)
            verify(TEMPLATE, MAC_TEMPLATE_HASH)
            print("Release template", TEMPLATE, flush=True)


def run_editor(cwd, flags):
    step = subprocess.run(
        [EXE, "--headless", *flags],
        cwd=cwd,
        check=False,
        stdin=subprocess.DEVNULL,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    errors = re.findall(
        r"^(?:(?:SCRIPT )?ERROR:|WARNING:|FATAL:).*", step.stdout, re.MULTILINE
    )
    if step.returncode or errors:
        raise RuntimeError("\n".join(errors[:24]) or step.stdout[-1400:])
    return step.stdout


def check_pack(pack):
    with TemporaryDirectory() as work:
        for script, report in [
            ("tools/check_pack.gd", r"^PACK failures=0 .*$"),
            ("godot/tests/script_check.gd", r"^SCRIPTS failures=0 files=[1-9]\d*$"),
            ("godot/tests/font_check.gd", r"^.* chars=[1-9]\d* missing=0\b.*$"),
        ]:
            output = run_editor(
                work,
                [
                    "--main-pack",
                    str(pack),
                    "--script",
                    str(ROOT / script),
                    "--quit-after",
                    "4",
                    "--",
                    str(ROOT / "godot"),
                ],
            )
            summary = re.search(report, output, re.MULTILINE)
            if not summary:
                raise RuntimeError(f"Missing report from {script}")
            print(summary[0], flush=True)


def build(destination):
    """Export beside the requested path so a failed build leaves no partial app."""
    destination = destination.expanduser().absolute()
    if destination.suffix != ".app":
        raise ValueError("Expected an output path ending in .app")
    if destination.exists():
        raise FileExistsError(
            f"Choose a new output path. Already exists: {destination}"
        )
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as job:
        app = Path(job) / destination.name
        for flags in [["--import"], ["--export-release", "macOS", str(app)]]:
            run_editor(ROOT / "godot", flags)
        subprocess.run(
            ["/usr/bin/codesign", "--verify", "--deep", "--strict", app], check=True
        )
        info = plistlib.loads((app / "Contents/Info.plist").read_bytes())
        if METAL_LOADING_KEY in info.get("LSEnvironment", {}):
            raise RuntimeError("The exported app must use the default Metal shader loader")
        (pack,) = (app / "Contents/Resources").glob("*.pck")
        print(f"Data pack {pack.name} ({pack.stat().st_size:,} bytes)", flush=True)
        check_pack(pack)
        app.rename(destination)
    print(f"Local build {destination}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--cache",
        type=Path,
        default=ROOT / ".runtime" / "downloads",
        help="Local directory of official, unmodified archives",
    )
    parser.add_argument(
        "--templates",
        action="store_true",
        help="Also prepare the macOS template for exporting a signed local build",
    )
    parser.add_argument(
        "--export",
        type=Path,
        metavar="FILE.app",
        help="Import the game and build a standalone universal Mac app with a local ad hoc signature",
    )
    options = parser.parse_args()
    prepare(options.cache, options.templates or options.export is not None)
    if options.export is not None:
        build(options.export)


if __name__ == "__main__":
    main()
