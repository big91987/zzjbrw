#!/usr/bin/env python3
"""Bind unmodified, full-resolution Godot captures into an offline field guide."""

import argparse
import base64
import os
import re
import struct
from pathlib import Path
from tempfile import TemporaryDirectory

from check_world import PNG, stills

IMAGE = re.compile(r'data-shot="([a-z0-9_]+)"')


def captures(source):
    # A source checkout can contain old shots from earlier play sessions.
    # Limit a photo run to the files actually reported by that process.
    if source.is_file() and source.suffix == ".log":
        log = source.read_text(encoding="utf-8")
        if "PHOTOS failures=0" not in log:
            raise ValueError(f"Not a completed photo run: {source}")
        return stills(log, source.parent)
    if not source.is_dir():
        raise FileNotFoundError(source)
    return [*source.glob("*.png"), *source.glob("*/*.png")]


def album(destination, sources):
    if destination.suffix != ".html":
        raise ValueError("Choose an .html file")
    if destination.exists():
        raise FileExistsError(destination)
    layout = Path(__file__).with_suffix(".html").read_text(encoding="utf-8")
    titles = IMAGE.findall(layout)
    if not titles or len(titles) != len(set(titles)):
        raise ValueError("Check image names in album.html")
    available = [file for source in sources for file in captures(source)]
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as tmp:
        page = Path(tmp) / destination.name
        with page.open("wb") as output:
            start = 0
            for match in IMAGE.finditer(layout):
                filename = match[1] + ".png"
                paths = [file for file in available if file.name == filename]
                if len(paths) != 1:
                    raise ValueError(
                        f"Expected one capture of {filename}, got {len(paths)}"
                    )
                raw = paths[0].read_bytes()
                if (
                    not raw.startswith(PNG)
                    or not raw.endswith(b"IEND\xaeB\x60\x82")
                    or min(struct.unpack(">II", raw[16:24])) < 360
                ):
                    raise ValueError(f"Invalid capture {paths[0]}")
                output.write(layout[start : match.end()].encode())
                output.write(b' src="data:image/png;base64,')
                output.write(base64.b64encode(raw))
                output.write(b'"')
                start = match.end()
            output.write(layout[start:].encode())
        os.link(page, destination)
    print(
        f"{len(titles)} captures, {destination.stat().st_size:,} bytes, {destination}"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument("shots", type=Path, nargs="+")
    args = parser.parse_args()
    album(args.destination, args.shots)
