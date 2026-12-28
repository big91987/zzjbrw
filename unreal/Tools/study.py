"""Read measured camera and frame data. Refuse incomplete or unrelated runs."""

import csv
import json
import math
import re
import statistics
import struct
import zlib
from pathlib import Path

SERIES = ("ridge_still", "ridge_pan", "shore_still", "shore_pan")
SHOTS = {"ridge": "scout", "shore": "shore"}


def check(condition, name):
    if not condition:
        raise ValueError(f"Invalid benchmark: {name}")


def screenshot(path):
    payload = path.read_bytes()
    check(payload.startswith(b"\x89PNG\r\n\x1a\n") and len(payload) > 8192, path)
    pos = 8
    pixels = bytearray()
    header = None
    while pos + 12 <= len(payload):
        length, kind = struct.unpack_from(">I4s", payload, pos)
        pos += 8
        check(pos + length + 4 <= len(payload), "truncated PNG")
        body = payload[pos : pos + length]
        (expected,) = struct.unpack_from(">I", payload, pos + length)
        check(zlib.crc32(kind + body) == expected, f"PNG checksum {path}")
        if kind == b"IHDR":
            header = struct.unpack(">IIBBBBB", body)
        if kind == b"IDAT":
            pixels.extend(body)
        pos += length + 4
        if kind == b"IEND":
            break
    check(
        header and header[:3] == (1600, 900, 8) and header[3] in (2, 6) and header[6] == 0,
        f"{path} viewport",
    )
    raw = zlib.decompress(pixels)
    check(len(raw) == (1 + 1600 * (4 if header[3] == 6 else 3)) * 900, "PNG data")
    check(len(set(raw[::193])) > 32, "image lacks scene detail")


def summarize(items):
    check(set(items) == set(SERIES), "missing camera series")
    output = {}
    for key in SERIES:
        values = items[key]
        check(len(values) == 150 and all(math.isfinite(t) and 0 < t < 60000 for t in values), key)
        median = statistics.median(values)
        output[key] = {
            "n": len(values),
            "median_ms": round(median, 4),
            "p95_ms": round(sorted(values)[math.ceil(len(values) * 0.95) - 1], 4),
            "fps_from_median": round(1000 / median, 2),
        }
    return output


def reference(folder, scene):
    log = (folder / "reference.log").read_text()
    check("REFERENCE 1600x900 errors=0" in log, "Godot completion")
    check("Apple M3 Max" in log or "Metal " in log, "Godot Metal")
    check(
        re.search(r"^BACKGROUND samples=[1-9]\d* visible=0 frontmost=0$", log, re.MULTILINE),
        "Godot window audit",
    )
    rows = {}
    for key, cfg in SHOTS.items():
        screenshot(folder / f"shots/reference/{key}.png")
        match = re.search(rf"^VIEW {key} (.*)$", log, re.MULTILINE)
        check(match, key)
        view = json.loads(match[1])
        target = scene[cfg]
        check(
            view["fov"] == target["fov"]
            and len(view["camera"]) == 12
            and all(abs(x - y) < 0.0002 for x, y in zip(view["camera"], target["camera"])),
            "Godot framing " + key,
        )
    for key, values in re.findall(r"^SERIES (\w+) (.*)$", log, re.MULTILINE):
        check(key not in rows, "duplicate series")
        rows[key] = json.loads(values)
    return summarize(rows)


def unreal(folder, scene, mode):
    log = (folder / "run.log").read_text(errors="replace")
    check(
        re.search(rf"RESERVOIR_PROFILE {mode} rhi=Metal\S* scale=100 vsync=0", log, re.IGNORECASE),
        "Metal profile",
    )
    check(f"RESERVOIR_COMPLETE {mode} frames=600 1600x900" in log, "UE completion")
    check(
        re.search(r"^BACKGROUND samples=[1-9]\d* visible=0 frontmost=0$", log, re.MULTILINE),
        "UE window audit",
    )
    for key, cfg in SHOTS.items():
        screenshot(folder / f"{key}.png")
        match = re.search(rf"RESERVOIR_VIEW {key} ([\d. -]+)", log)
        check(match, "missing UE camera " + key)
        values = list(map(float, match[1].split()))
        c = scene[cfg]["camera"]
        yaw = -math.degrees(math.atan2(c[6], c[8]))
        pitch = -math.degrees(math.asin(c[7]))
        hfov = 2 * math.degrees(math.atan(math.tan(math.radians(scene[cfg]["fov"]) / 2) * 16 / 9))
        expected = [-c[11] * 100, c[9] * 100, c[10] * 100, yaw, pitch, hfov]
        check(
            len(values) == 6 and all(abs(a - b) < 0.015 for a, b in zip(expected, values)),
            "UE framing " + key,
        )
    screenshot(folder / "hunter.png")
    rows = {key: [] for key in SERIES}
    with (folder / "frames.csv").open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            series = rows[row["series"]]
            check(int(row["frame"]) == len(series) + 1, "frame sequence")
            series.append(float(row["ms"]))
    return summarize(rows)


def report(folder, results):
    # A single-engine result contains no comparison or estimate.
    summary = {"viewport": [1600, 900], "scale": 1, "warmup": 90, "results": results}
    if set(results) == {"godot", "lumen", "screen"}:
        summary["change_in_median_frame_time_pct"] = {
            name: {
                key: round(
                    100
                    * (results[name][key]["median_ms"] / results["godot"][key]["median_ms"] - 1),
                    2,
                )
                for key in SERIES
            }
            for name in ("lumen", "screen")
        }
    (Path(folder) / "results.json").write_text(json.dumps(summary, indent=2) + "\n")
    for name, groups in results.items():
        for key, row in groups.items():
            print(
                f"{name:8} {key:12} median {row['median_ms']:.3f} ms   p95 {row['p95_ms']:.3f} ms"
            )
    print("Saved", Path(folder) / "results.json", flush=True)
