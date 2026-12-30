"""Read measured camera and frame data. Refuse incomplete or unrelated runs."""

import csv
import itertools
import json
import math
import re
import statistics
import struct
import zlib
from pathlib import Path

SERIES = ("ridge_still", "ridge_pan", "shore_still", "shore_pan")
SHOTS = {"ridge": "scout", "shore": "shore"}
# Rear sunset for the opening, then two passes from the same side camera.
DRIVE_SUN = (0, 1, 0)
ACTION_LENGTHS = (210, 180, 210, 150, 300, 300, 120, 120, 105, 105)
BRIDGE_FRAMES = {
    name: (sum(ACTION_LENGTHS[:take]) + 17, sum(ACTION_LENGTHS[:take]) + 36)
    for take, name in ((6, "causeway"), (7, "bridge"))
}
VIEWS = (
    "opening",
    "tank_sunset",
    "tank_noon",
    "01_water_sunset",
    "02_water_noon",
    "03_cannon_flight",
    "ignition",
    "04_cannon_explosion",
    "05_cannon_smoke_cloud",
    "06_missile_salvo",
    "07_laser_thunder",
    "08_plan3_ridge_assets",
    "turn_entry",
    "turn_settled",
    "wind",
    "shallows",
    "basin",
    "spray",
    "impact",
    "mist",
    "ridge_noon",
    "verge",
    "software_return",
    "hardware_request",
    "release",
    "entry",
    "floating",
    "canopy",
    "meadow",
    "spillway",
    "wall_once",
    "wall_twice",
    "bridge",
    "bridge_later",
    "causeway",
    "causeway_later",
    "shoreline",
    "outcrop",
    "power_station",
    "gate_side",
)


def check(condition, name):
    if not condition:
        raise ValueError(f"Invalid benchmark: {name}")


def rock_support(log):
    rock = re.search(
        r"RESERVOIR_ROCK_SUPPORT checked=(\d+) seated=(\d+) gap_cm=(-?[\d.]+)", log
    )
    check(
        rock and int(rock[1]) >= int(rock[2]) > 0 and float(rock[3]) <= 0.01,
        "rock suspended above the surveyed bed",
    )
    return {"checked": int(rock[1]), "lowered": int(rock[2]), "gap_cm": float(rock[3])}


def concrete_drop(log):
    sink = re.search(
        r"RESERVOIR_SINK pieces=(\d+) sunk=(\d+) mass_kg=([\d.]+) depth_cm=(-?[\d.]+)",
        log,
    )
    check(
        sink
        and int(sink[1]) == int(sink[2]) > 1
        and abs(float(sink[3]) - 1150) < 0.1
        and 110 < float(sink[4]) < 420,
        "concrete fragments did not settle underwater with their original mass",
    )
    return {
        "pieces": int(sink[1]),
        "sunk": int(sink[2]),
        "mass_kg": float(sink[3]),
        "mean_depth_cm": float(sink[4]),
    }


def shore_contact(log, wet_count):
    # Both takes log unsupported components. Keep each diagnostic with its shot.
    log = log.partition("RESERVOIR_ROCK_BREAK ")[0]
    wet = re.search(
        r"RESERVOIR_SHORE_SINK wet=(\d+) submerged=(\d+) mass_kg=([\d.]+) max_depth_cm=([\d.]+)",
        log,
    )
    check(
        wet
        and int(wet[1]) == wet_count
        and 0 < int(wet[2]) <= wet_count
        and float(wet[3]) > 0
        and float(wet[4]) > 10,
        "no submerged concrete at the shore",
    )
    support = re.search(
        r"RESERVOIR_SHORE_SUPPORT partial=(\d+) supported=(\d+) direct=(\d+) linked=(\d+) probe_cm=([\d.]+)",
        log,
    )
    check(
        support
        and 0 < int(support[1]) == int(support[2]) == wet_count - int(wet[2])
        and int(support[3]) > 0
        and int(support[3]) + int(support[4]) >= int(support[2])
        and 0 < float(support[5]) <= 1.5
        and "RESERVOIR_NO_SUPPORT" not in log,
        "partly submerged concrete missing a path to the lake bed",
    )
    return {
        "wet": int(wet[1]),
        "submerged": int(wet[2]),
        "partly_submerged": int(support[1]),
        "supported": int(support[2]),
        "probe_cm": float(support[5]),
        "mass_kg": float(wet[3]),
        "max_depth_cm": float(wet[4]),
    }


def rock_damage(log, take):
    log = log.rpartition("RESERVOIR_SHORE_SINK ")[2]
    log, marker, test_log = log.partition("RESERVOIR_ROCK_PROBES_BEGIN")
    probes = re.search(
        r"RESERVOIR_ROCK_PROBES models=(\d+) whole=(\d+) partial=(\d+) collidable=(\d+) dynamic=(\d+)",
        test_log,
    )
    samples = re.findall(
        r"RESERVOIR_ROCK_BREAK mesh=(\w+) repeat=0 pieces=(\d+) remaining=([01]) ",
        test_log,
    )
    check(
        marker
        and probes
        and int(probes[1]) == int(probes[2]) + int(probes[3])
        and min(int(probes[2]), int(probes[3])) > 0
        and int(probes[4])
        >= int(probes[1])
        == len(samples)
        == len({s[0] for s in samples})
        and all(int(s[1]) >= 2 for s in samples)
        and sum(int(s[2]) for s in samples) == int(probes[3])
        and sum(int(s[1]) for s in samples) == int(probes[5])
        and f"RESERVOIR_ROCK_RESET restored={len(samples)}\n" in test_log
        and "RESERVOIR_ROCK_REJECTED" not in test_log,
        "missing collision, fracture, physics or reset of shoreline rock types",
    )
    cuts = re.findall(
        r"RESERVOIR_ROCK_BREAK mesh=(\w+) repeat=(\d+) pieces=(\d+) remaining=(\d+) flooded=(\d+) "
        r"at_cm=([-\d.]+),([-\d.]+),([-\d.]+) water_cm=([-\d.]+) ms=([\d.]+)",
        log,
    )
    shots = [r["frame"] for r in take if r["shot"]]
    check(
        len(shots) == len(cuts) == 2
        and "RESERVOIR_ROCK_REJECTED" not in log
        and cuts[0][0] == cuts[1][0]
        and [c[1] for c in cuts] == ["0", "1"]
        and cuts[0][3] == "1"
        and min(int(c[2]) for c in cuts) > 1
        and min(abs(float(c[7]) - float(c[8])) for c in cuts) < 130
        and sum(int(c[4]) for c in cuts) > 0
        and "RESERVOIR_ROCK_RESET restored=1" in log,
        "missing repeat hit, open channel or rock reset",
    )
    advance = math.dist(list(map(float, cuts[0][5:8])), list(map(float, cuts[1][5:8])))
    costs = re.findall(
        r"RESERVOIR_ROCK_COST split_ms=([\d.]+) bodies_ms=([\d.]+) water_ms=([\d.]+) radius_cm=([\d.]+)",
        log,
    )
    check(
        len(costs) == len(cuts)
        and all(
            0 < float(row[3]) <= 94
            and 0 < sum(map(float, row[:3])) <= float(cut[9]) + 0.03
            for row, cut in zip(costs, cuts)
        ),
        "incomplete or inconsistent rock cut timing or impulse",
    )
    verified_vertices = 0
    for part, count in (
        (log, sum(int(c[3]) for c in cuts)),
        (test_log, int(probes[3])),
    ):
        surfaces = re.findall(
            r"RESERVOIR_CUT_SURFACE vertices=(\d+) matched=(\d+) outside=(\d+)", part
        )
        check(
            len(surfaces) == count
            and all(
                0 < 0.95 * int(vertices) <= int(matched) <= int(vertices)
                and int(outside) == 0
                for vertices, matched, outside in surfaces
            ),
            "missing cut collision or collision vertices outside the remaining rock",
        )
        verified_vertices += sum(int(s[1]) for s in surfaces)
    check(
        advance > 10 and take[-1]["entries"] > 0 and take[-1]["moved"] > 0,
        "rock face did not recede or fragments did not enter the lake",
    )
    support = re.search(
        r"RESERVOIR_FRAGMENT_SUPPORT partial=(\d+) supported=(\d+) direct=(\d+) linked=(\d+) probe_cm=([\d.]+) "
        r"submerged=(\d+) pieces=(\d+) mass_kg=([\d.]+)",
        log,
    )
    masses = re.findall(
        rf"RESERVOIR_BREAK mesh={re.escape(cuts[0][0])} pieces=\d+ mass_kg=([\d.]+)",
        log,
    )
    check(
        support
        and int(support[1]) == int(support[2])
        and int(support[2]) <= int(support[3]) + int(support[4]) <= int(support[7])
        and 0 < float(support[5]) <= 1.5
        and 0 < int(support[6]) <= int(support[7]) - int(support[1])
        and "RESERVOIR_NO_SUPPORT" not in log
        and len(masses) == 2
        and abs(sum(map(float, masses)) - float(support[8])) < 0.1,
        "unsupported rock fragments or change in ejected mass",
    )
    return {
        "source": cuts[0][0],
        "models_checked": int(probes[1]),
        "collidable": int(probes[4]),
        "probe_bodies": int(probes[5]),
        "matched_cut_vertices": verified_vertices,
        "whole": int(probes[2]),
        "partial": int(probes[3]),
        "shots": list(map(int, shots)),
        "removed_pieces": [int(c[2]) for c in cuts],
        "separation_cm": round(advance, 2),
        "opened_cells": sum(int(c[4]) for c in cuts),
        "cut_ms": [float(c[9]) for c in cuts],
        "radius_cm": [float(row[3]) for row in costs],
        "split_ms": [float(row[0]) for row in costs],
        "bodies_ms": [float(row[1]) for row in costs],
        "water_ms": [float(row[2]) for row in costs],
        "prepared": len(re.findall(r"RESERVOIR_ROCK_PREPARED ready=[01]", log)),
        "ready": log.count("RESERVOIR_ROCK_PREPARED ready=1"),
        "mass_kg": float(support[8]),
        "submerged": int(support[6]),
        "partly_submerged": int(support[1]),
        "supported": int(support[2]),
        "pieces": int(support[7]),
    }


def gate_spray(log):
    samples = re.findall(
        r"RESERVOIR_SPRAY drops=(\d+) rising=(\d+) volumes=(\d+) hot=(\d+) extinction=([\d.]+)",
        log,
    )
    check(
        len(samples) == 2
        and all(
            0 < int(rising) < int(drops)
            and int(volumes) > 0
            and not int(hot)
            and float(extinction) > 0
            for drops, rising, volumes, hot, extinction in samples
        ),
        "missing moving spray or unlit scattering volume at the spillway",
    )
    return [
        {"drops": int(d), "rising": int(r), "volumes": int(v), "extinction": float(e)}
        for d, r, v, _, e in samples
    ]


def liquid_surface(log):
    result = re.search(
        r"RESERVOIR_FLIP particles=(\d+) rising=(\d+) down=(\d+) before=([\d.]+) after=([\d.]+) "
        r"vertices=(\d+) triangles=(\d+) passed_m3=([\d.]+)",
        log,
    )
    check(
        result
        and int(result[1]) >= int(result[2]) + int(result[3])
        and min(int(result[2]), int(result[3])) > 0
        and 0 <= float(result[5]) < 0.15 * float(result[4])
        and int(result[6]) > 0
        and int(result[7]) > 124800
        and float(result[8]) > 0,
        "inactive liquid volume, pressure projection or return current",
    )
    return {
        "particles": int(result[1]),
        "rising": int(result[2]),
        "plunging": int(result[3]),
        "residual_fraction": float(result[5]) / float(result[4]),
        "vertices": int(result[6]),
        "triangles": int(result[7]),
        "passed_m3": float(result[8]),
    }


def screenshot(path, width=1600, height=900):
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
        header
        and header[:3] == (width, height, 8)
        and header[3] in (2, 6)
        and header[6] == 0,
        f"{path} viewport",
    )
    raw = zlib.decompress(pixels)
    check(len(raw) == (1 + width * (4 if header[3] == 6 else 3)) * height, "PNG data")
    check(len(set(raw[::193])) > 32, "image lacks scene detail")


def fine_contrast(tile):
    """Measure detail at the player viewport scale, ignoring smooth gradients."""
    from PIL import ImageChops, ImageStat

    w, h = tile.size
    above = tile.crop((0, 0, w, h - 6))
    below = tile.crop((0, 6, w, h))
    middle = tile.crop((0, 3, w, h - 3))
    average = ImageChops.add(above, below, scale=2)
    return ImageStat.Stat(ImageChops.difference(middle, average)).mean[0]


def bridge_motion(folder, log):
    """Separate wind-driven changes in two reflections from whole-camera motion."""
    probes = re.findall(
        r"RESERVOIR_BRIDGE count=(\d+) height_mm=([\d.]+) slope=([\d.]+) velocity_mm_s=([\d.]+)",
        log,
    )
    check(len(probes) == 2, "missing bridge water probes")
    samples = []
    for probe in probes:
        count, rms, slope, speed = map(float, probe)
        check(
            count >= 9000 and 0.25 < rms < 50 and 0.005 < slope < 0.4 and speed > 1,
            "flat or invalid bridge water field",
        )
        samples.append({"height_mm": rms, "slope": slope, "velocity_mm_s": speed})
    paths = {
        name: (folder / f"{name}.png", folder / f"{name}_later.png")
        for name in BRIDGE_FRAMES
    }
    return {"samples": samples, **reflection_changes(paths)}


def pier_bending(first, second):
    """Compare shape changes in three sunlit piers and their reflected faces."""

    # The fixed pipe bridge view is normalized to 1600 x 900. Track each
    # bright stripe by its horizontal light centroid above the local background.
    def center(image, x0, x1, y):
        row = image.crop((x0, y, x1, y + 1)).tobytes()
        start, end = statistics.mean(row[:5]), statistics.mean(row[-5:])
        gradient = (end - start) / (len(row) - 1)
        weights = [max(0, v - start - i * gradient) for i, v in enumerate(row)]
        total = sum(weights)
        check(total > 0, "missing sunlit pier or its reflection")
        return sum(i * w for i, w in enumerate(weights)) / total

    def bending(x0, x1, rows):
        shift = [center(second, x0, x1, y) - center(first, x0, x1, y) for y in rows]
        # Translation and a change of tilt alone still leave a straight line.
        tilt, offset = statistics.linear_regression(rows, shift)
        residual = [(d - tilt * y - offset) ** 2 for y, d in zip(rows, shift)]
        return math.sqrt(statistics.mean(residual))

    faces = ((611, 691), (940, 1044), (1237, 1353))
    solid = [bending(*face, range(452, 488)) for face in faces]
    reflected = [bending(*face, range(542, 612)) for face in faces]
    return statistics.median(solid), statistics.median(reflected)


def reflection_changes(paths):
    from PIL import Image, ImageChops, ImageFilter, ImageStat

    result = {}
    for name, water, fixed in (
        ("bridge", (612, 552, 1430, 736), (302, 305, 1090, 373)),
        ("causeway", (445, 631, 1099, 865), (605, 161, 830, 215)),
    ):
        frames = []
        for path in paths[name]:
            with Image.open(path) as source:
                # Compare the same area at all three native capture sizes.
                # Filter before differencing to reject pixel-scale ray noise.
                image = source.convert("L").resize((1600, 900))
                frames.append(image.filter(ImageFilter.GaussianBlur(2.5)))
        delta = ImageChops.difference(*frames)
        moving, stable = (
            ImageStat.Stat(delta.crop(area)).mean[0] for area in (water, fixed)
        )
        check(
            moving > max(2.0, stable * 1.5), f"{name} reflection frozen or camera moved"
        )
        if name == "bridge":
            pier, reflection = pier_bending(*frames)
            check(reflection > max(0.25, pier * 1.5), "rigid pier reflection")
        result[name] = {
            "water_delta": round(moving, 3),
            "structure_delta": round(stable, 3),
        }
    return result


def water_shadows(folder):
    """Measure open water and the restored left outcrop's shadow separately."""
    from PIL import Image, ImageStat

    results = {}
    for name, area in (
        ("01_water_sunset", (369, 750, 631, 865)),
        # Stay above the concrete barriers, which enter the view at y=635.
        ("02_water_noon", (65, 603, 527, 633)),
    ):
        path = folder / (name + ".png")
        screenshot(path)
        with Image.open(path) as image:
            tile = image.crop(area).convert("L")
            luma = ImageStat.Stat(tile)
            if name == "01_water_sunset":
                # Below the newly seated overhang, before the open foreground.
                shadow = image.crop((212, 683, 359, 747)).convert("L")
                shade = ImageStat.Stat(shadow)
                black = sum(shadow.histogram()[:4]) / shade.count[0]
                check(black < 0.03 and shade.stddev[0] > 1.5, "crushed rock shadow")
                # In the original blurry reflection the open patch scored
                # 0.71 even though the nearby chimney gave a strong gradient.
                detail = fine_contrast(tile)
                check(detail > 1.5, f"blurred reflection (contrast {detail:.2f})")
                results["rock_shadow"] = {
                    "luma": round(shade.mean[0], 2),
                    "deviation": round(shade.stddev[0], 2),
                    "black_fraction": round(black, 4),
                }
                results["ripple_contrast"] = round(detail, 2)
        mean, deviation = luma.mean[0], luma.stddev[0]
        check(
            25 < mean < 240 and deviation > 1.5,
            f"{name} clipped or flat water (luma {mean:.1f}, deviation {deviation:.1f})",
        )
        results[name] = {"luma": round(mean, 2), "deviation": round(deviation, 2)}
    return results


def water_motion(folder):
    """Compare moving reflections with fixed ground in the same two frames."""
    from PIL import Image, ImageChops, ImageStat

    with (
        Image.open(folder / "wind.png") as first,
        Image.open(folder / "shallows.png") as second,
    ):
        delta = ImageChops.difference(first.convert("L"), second.convert("L"))
    # This view is held for 29 ticks. Exclude the drifting log, grass, and
    # the bank itself so moving objects cannot make a still lake pass.
    ripples = ImageStat.Stat(delta.crop((158, 317, 494, 498))).mean[0]
    ground = ImageStat.Stat(delta.crop((1355, 710, 1546, 854))).mean[0]
    check(
        ripples > ground + 1.5,
        f"still reflections (water {ripples:.2f}, ground {ground:.2f})",
    )
    return {"water": round(ripples, 2), "ground": round(ground, 2)}


def check_play_settings(log, *, switches=False):
    # The original game started with a hidden cursor and never logged a mode change.
    check(
        "Player bShowMouseCursor Changed, False -> True" in log,
        "missing visible pointer at game start",
    )
    check(
        not re.search(
            r"LogViewport:.*(?:MouseLockMode Changed, .* -> Lock(?:Always|InFullscreen)|"
            r"MouseCaptureMode Changed, .* -> CapturePermanently|"
            r"bShowMouseCursor Changed, .* -> False)",
            log,
        ),
        "permanent pointer lock or hidden desktop cursor",
    )
    check(
        "UpdatePlanarReflectionContents_RenderThread" not in log,
        "planar capture still running",
    )
    modes = re.findall(
        r"RESERVOIR_HWRT supported=([01]) requested=([01]) enabled=([01])", log
    )
    check(modes, "missing ray tracing capabilities")
    supported = modes[0][0]
    expected_modes = [(supported, "1", supported)]
    if switches:
        expected_modes += [(supported, "0", "0"), (supported, "1", supported)]
    check(modes == expected_modes, "hardware ray tracing selection or recovery")
    check(
        "Dynamic ray tracing instance skipped" not in log, "missing ray traced geometry"
    )
    check("RESERVOIR_CUT_REJECTED" not in log, "fracture could not build a valid body")
    for setting, expected in (
        ("r.Water.SingleLayer.Reflection", 1),
        ("r.Water.SingleLayer.Reflection.Denoising", 1),
        ("r.Shadow.Virtual.Enable", 1),
        ("r.Water.SingleLayer.ShadersSupportVSMFiltering", 1),
        ("r.Water.SingleLayer.VSMFiltering", 1),
        ("r.RayTracing.Enable", supported),
        ("r.Lumen.HardwareRayTracing", supported),
        ("r.Lumen.HardwareRayTracing.LightingMode", 1),
        ("r.RayTracing.NumAlwaysResidentLODs", 0),
        ("r.RayTracing.ResidentGeometryMemoryPoolSizeInMB", 1024),
        ("r.ScreenPercentage", 100),
        ("r.SecondaryScreenPercentage.GameViewport", 100),
        ("r.DynamicRes.OperationMode", 0),
        ("r.AntiAliasingMethod", 4),
        ("r.TSR.History.ScreenPercentage", 200),
        ("r.Lumen.Reflections.DownsampleFactor", 1),
    ):
        check(f'{setting} = "{expected}"' in log, setting)
    return supported == "1"


def check_native_view(log, width, height):
    """Verify what the GPU processed, even if the window and PNG are the requested size."""
    size = f"{width}x{height}"
    passes = re.findall(
        r"TemporalSuperResolution\([^\n)]*\) (\d+x\d+) -> (\d+x\d+)", log
    )
    check(set(passes) == {(size, size)}, f"expected native {size} scene, got {passes}")
    history = re.findall(r"TSR UpdateHistory\([^\n)]*\) (\d+x\d+)", log)
    check(
        len(history) == len(passes) and set(history) == {f"{2 * width}x{2 * height}"},
        f"unexpected TSR history for {size}: {history}",
    )


def opening_speed(log):
    """Read the live game loop after GPU profiling and screenshot readback finish."""
    runs = re.findall(
        r"(\d+) frames collected over +([\d.]+) seconds, "
        r"disregarding +([\d.]+) seconds \((\d+) frames\) for a +([\d.]+) FPS average",
        log,
    )
    check(len(runs) == 1, "expected one FPS chart")
    count, elapsed, ignored_time, ignored_frames, average = runs[0]
    frames, seconds, fps = int(count), float(elapsed), float(average)
    check(
        frames == 120 and int(ignored_frames) == 0 and float(ignored_time) == 0,
        "expected 120 live frames without discards",
    )
    # UE rounds both fields to two decimal places.
    check(
        seconds > 0
        and fps > 0
        and abs(fps * seconds - frames) <= 0.005 * (fps + seconds) + 0.000025,
        "inconsistent FPS average",
    )
    return {"frames": frames, "seconds": seconds, "fps": fps}


def graphics_frames(log):
    """Inclusive GPU time of the graphics queue, not the sum of nested passes."""
    chunks = re.split(r"GPU Profile for Frame (\d+) - Graphics pipeline 0", log)
    samples = []
    for frame, block in zip(chunks[1::2], chunks[2::2]):
        for line in block.splitlines():
            if "<root>" not in line:
                continue
            values = re.findall(r"([\d.]+) ms", line)
            check(len(values) == 2 and float(values[-1]) > 0, "GPU time")
            samples.append({"frame": int(frame), "gpu": float(values[-1])})
            break
    ids = [s["frame"] for s in samples]
    check(len(ids) == 5 and ids == sorted(set(ids)), "five distinct GPU captures")
    return samples


def wall_cuts(log):
    """Match each wall to its own preparation, ignoring nearby crates and barriers."""
    walls = []
    for cut in log.split("RESERVOIR_CUT_TIMING ")[1:]:
        body = re.search(
            r"RESERVOIR_BREAK mesh=(\S+) pieces=(\d+) .*? ms=([\d.]+)", cut
        )
        check(body, "cut without a registered body")
        if body[1] != "SM_RefFortWall_01":
            continue
        prepared = re.search(r"predicted=([01]) ready=([01])\b", cut.split("\n", 1)[0])
        check(prepared, "missing wall preparation")
        predicted, ready = (value == "1" for value in prepared.groups())
        check(predicted or not ready, "invalid wall preparation")
        walls.append(
            {
                "pieces": int(body[2]),
                "break_ms": float(body[3]),
                "predicted": predicted,
                "ready": ready,
            }
        )
    # The last scene fires directly at an intact wall. Readiness depends on
    # worker scheduling, so record it without enforcing a machine speed.
    check(walls and walls[-1]["predicted"], "direct shell missed wall preparation")
    return walls


def settling(log):
    """Only a stone present before and after the second shot can count as woken."""
    samples = re.findall(
        r"RESERVOIR_SETTLING shot=(\d+) loose=(\d+) sleeping=(\d+) moved_again=(\d+)",
        log,
    )
    check([s[0] for s in samples] == ["1", "2"], "missing two settling samples")
    first, second = [
        dict(zip(("loose", "sleeping", "moved_again"), map(int, row[1:])))
        for row in samples
    ]
    check(
        all(0 < s["sleeping"] <= s["loose"] for s in (first, second))
        and first["moved_again"] == 0
        and 0 < second["moved_again"] <= min(first["sleeping"], second["loose"]),
        "missing sleep or renewed motion of previously sleeping stones",
    )
    return [first, second]


def check_pointer(log):
    check(
        "RESERVOIR_MOUSE idle=1 releases=4 pause=1 hud=1 resume=1 refocus=1" in log
        and "RESERVOIR_CLICK tap=1 aim=1 drag=1 raw=1 hold=1 menu=1" in log,
        "mouse release, click, drag, pause menu or window reactivation",
    )


def paused_frames(folder):
    from PIL import Image, ImageChops, ImageStat

    menu, clean = folder / "pause_menu.png", folder / "pause_clean.png"
    screenshot(menu)
    screenshot(clean)
    with Image.open(menu) as first, Image.open(clean) as second:
        change = ImageChops.difference(first.convert("RGB"), second.convert("RGB"))
    # The overlay disappears in the center. TSR may still converge elsewhere.
    center = ImageStat.Stat(change.crop((620, 325, 980, 575)).convert("L")).mean[0]
    edge = ImageStat.Stat(change.crop((0, 0, 500, 900)).convert("L")).mean[0]
    check(center > 12 and edge < 5, "pause menu did not clear on the same view")


def visuals(folder, log):
    """Sanity checks for real viewport captures. Appearance still needs human review."""
    from PIL import Image, ImageStat

    hardware = check_play_settings(log, switches=True)
    check_native_view(log, 1600, 900)
    for setting, expected in (
        ("p.Chaos.Solver.Collision.CullDistance", "1"),
        ("p.Chaos.Collision.MinCullDistanceScale", "0.5"),
        ("p.Chaos.Solver.Sleep.PartialIslandSleep", "false"),
    ):
        check(f'{setting} = "{expected}"' in log, setting)
    check_pointer(log)
    check("RESERVOIR_PAUSE frozen=1 resumed=1" in log, "mouse release or pause timing")
    # A water draw alone is insufficient. The old material drew the lake, too,
    # but skipped the single-layer Lumen reflection pass.
    check(
        "GPU Profile for Frame" in log and "SLW::LumenReflections" in log,
        "water GPU pass",
    )
    hit_lighting = bool(re.search(r"\bHardwareRayTracingRGS hit-lighting\b", log))
    water_trace = log.split("SLW::LumenReflections", 1)[1].split("SLW::Composite", 1)[0]
    reflected = "ReflectionHardwareRayTracingRGS hit-lighting" in water_trace
    check(
        hit_lighting == hardware and reflected == hardware,
        "Lumen GI and reflection GPU passes",
    )
    check(
        re.search(
            r"^BACKGROUND samples=[1-9]\d* visible=0 frontmost=0$", log, re.MULTILINE
        ),
        "viewport window audit",
    )
    check(
        "RESERVOIR_OFFSCREEN activation=prohibited" in log,
        "AppKit activation prohibited",
    )
    check(
        "RESERVOIR_WAVE_FILTER aniso_linear=1" in log, "anisotropic linear wave filter"
    )
    check(
        f"RESERVOIR_VERIFY_COMPLETE shots={len(VIEWS)} 1600x900" in log, "capture count"
    )
    for name in VIEWS:
        screenshot(folder / f"{name}.png")
    paused_frames(folder)
    water = water_shadows(folder)
    water["bridge_motion"] = bridge_motion(folder, log)
    dynamics = re.search(
        r"RESERVOIR_WAVES fields=1 mips=(\d+),(\d+) gate=1 wet=1 "
        r"flow=([\d.]+) current=(-?[\d.]+) foam=([\d.]+) spray=(\d+) froth_m=([\d.]+)",
        log,
    )
    check(dynamics is not None, "missing live wind or spillway field")
    mips, fine, flow, current, foam, drops, froth = map(float, dynamics.groups())
    check((mips, fine) == (9, 8), "incomplete spectral filtering")
    gate = re.search(r"RESERVOIR_GATE flow_m3s=([\d.]+) lanes=(\d+) hz=(\d+)", log)
    plunge = re.search(
        r"RESERVOIR_PLUNGE step_cm=([\d.]+) openings=(\d+) falling=(\d+) peak_cm=([\d.]+)",
        log,
    )
    check(
        gate
        and (int(gate[2]), int(gate[3])) == (128, 48)
        and abs(float(gate[1]) - flow) < 0.001
        and plunge
        and 0 < float(plunge[1]) <= 6.25
        and 0 < int(plunge[2]) < int(gate[2])
        and int(plunge[3]) > 0
        and 2 < float(plunge[4]) <= 38,
        "inactive free jets, airborne droplets or plunge field",
    )
    check(
        flow > 0 and current < 0 and 0 < foam <= 1 and drops > 0 and 0 < froth <= 0.38,
        "inactive spillway",
    )
    sun = {
        int(i): {"elevation": float(e), "azimuth": float(a)}
        for i, e, a in re.findall(
            r"RESERVOIR_SUN weather=(\d+) elevation=(-?[\d.]+) azimuth=([\d.]+)", log
        )
    }
    check(sun.keys() == {0, 1, 2}, "missing physical sky measurements")
    check(
        0 < sun[2]["elevation"] < sun[0]["elevation"] < sun[1]["elevation"] < 90,
        "invalid sun elevation",
    )
    check(
        0 < sun[2]["azimuth"] < 180 < sun[1]["azimuth"] < sun[0]["azimuth"] < 360,
        "sun directions changed",
    )
    with (
        Image.open(folder / "tank_sunset.png") as dusk,
        Image.open(folder / "tank_noon.png") as noon,
    ):
        from PIL import ImageChops

        paint = dusk.convert("L")
        # Avoid panel edges, rivets, markings and cast shadows. When UV0 was
        # constant these two panels still responded to the sun but both had
        # just 0.44 levels of fine contrast at the 1600 x 900 player viewport.
        panels = [(780, 591, 862, 621), (965, 594, 1045, 641)]
        contrast = [fine_contrast(paint.crop(box)) for box in panels]
        check(min(contrast) > 1, f"flat tank paint {contrast}")
        delta = ImageChops.difference(paint, noon.convert("L")).crop(
            (560, 365, 1040, 604)
        )
        paint_delta = ImageStat.Stat(delta).mean[0]
        check(paint_delta > 2, "vehicle remains unchanged across sun directions")
    forest = re.search(r"RESERVOIR_FOREST instances=(\d+) species=(\d+)", log)
    check(forest and int(forest[1]) and int(forest[2]), "missing hillside trees")
    rocks = re.search(
        r"RESERVOIR_ROCKS instances=(\d+) triangles=(\d+) blocked=(\d+)", log
    )
    check(
        rocks and all(map(int, rocks.groups())),
        "cooked rock boundaries not in water grid",
    )
    bank = re.search(r"RESERVOIR_BANK contacts=(\d+)", log)
    gravel = re.search(r"RESERVOIR_GRAVEL stones=(\d+)", log)
    check(
        bank and gravel and min(int(bank[1]), int(gravel[1])) > 0,
        "missing nearshore bed or gravel",
    )
    damage = re.search(
        r"RESERVOIR_DAMAGE loose=(\d+) held=(\d+) lost_support=(\d+) moved=(\d+)", log
    )
    check(
        damage and min(map(int, damage.groups())) > 0,
        "missing local collapse and remaining support",
    )
    rehit = re.search(
        r"RESERVOIR_REHIT before_kg=([\d.]+) after_kg=([\d.]+) walls=1\b", log
    )
    check(
        rehit and float(rehit[1]) > float(rehit[2]) >= 0,
        "second shell did not remove standing masonry",
    )
    terrain = re.search(
        r"RESERVOIR_SURFACE soil=1 materials=(\d+) min_cm=(-?[\d.]+) max_cm=(-?[\d.]+)",
        log,
    )
    check(
        terrain
        and int(terrain[1]) > 1
        and float(terrain[3]) - float(terrain[2]) > 0.05,
        "cooked terrain and wet film",
    )
    check(
        re.findall(r"RESERVOIR_BEAM frame=(\d+) active=(\d+)", log)
        == [("275", "1"), ("284", "0")],
        "beam trigger or release failed",
    )
    clouds = re.findall(
        r"RESERVOIR_PLUME frame=(\d+) volumes=(\d+) hot=(\d+) cd=([\d.]+)", log
    )
    check(
        [int(t[0]) for t in clouds] == [115, 126, 158]
        and all(int(t[1]) for t in clouds),
        f"plume expansion and advection {clouds}",
    )
    intensity = [float(t[3]) for t in clouds]
    check(
        intensity[0] > intensity[1] > intensity[-1] == 0,
        f"thermal emission did not decay {intensity}",
    )
    # Metal attributes some work to the surrounding encoder. Preserve zero
    # time subevents in the capture and require the actual scattering and shadow dispatches.
    gpu = [line for line in log.splitlines() if "LogRHI:" in line and "ms" in line]
    for event in (
        "HeterogeneousVolumeComponent_",
        "RenderSingleScatteringWithLiveShadingCS",
        "RenderVolumetricShadowMapForLightWithLiveShadingCS",
        "FHeterogeneousVolumesCompositeCS",
    ):
        check(any(event in line for line in gpu), f"missing GPU dispatch {event}")
    contact = re.search(r"RESERVOIR_BUOYANCY ([^\r\n]+)", log)
    check(contact, "missing Chaos water test")
    bodies = {k: float(v) for k, v in re.findall(r"(\w+)=(-?[\d.]+)", contact[1])}
    check(
        bodies["seconds"] >= 5
        and 0.05 < bodies["box"] < 0.95
        and bodies["concrete"] > 0.95
        and 110 < bodies["sunk_cm"] < 420
        and bodies["drift_cm"] > 10
        and bodies["heave_cm"] > 0.07,
        f"rigid body immersion {bodies}",
    )
    with Image.open(folder / "opening.png") as image:
        # The sun used to wipe out the bridge in the left third of the frame.
        bridge = image.crop((62, 260, 470, 378)).convert("L")
        clipped = sum(bridge.histogram()[248:]) / (bridge.width * bridge.height)
        check(clipped < 0.18, f"bridge highlights clipped ({clipped:.1%})")
    # The camera is stationary between these two frames. Allow for animated water,
    # foliage and exposure adaptation, but flag a large flash on entering the view.
    levels = []
    for name in ("turn_entry", "turn_settled"):
        with Image.open(folder / f"{name}.png") as image:
            # The outcrop begins at x=997. Stay between it and the turret.
            lake = image.crop((942, 370, 995, 438)).convert("L")
            levels.append(ImageStat.Stat(lake).mean[0])
    check(abs(levels[1] - levels[0]) < 35, f"turn brightness jump {levels}")
    return {
        "water": water,
        "motion_delta": water_motion(folder),
        "sun": [sun[k] for k in sorted(sun)],
        "wind_mips": [int(mips), int(fine)],
        "spillway": {
            "liquid": liquid_surface(log),
            "lanes": int(gate[2]),
            "pool_cell_cm": float(plunge[1]),
            "openings": int(plunge[2]),
            "airborne_drops": int(plunge[3]),
            "peak_cm": float(plunge[4]),
            "m3_s": flow,
            "speed_m_s": -current,
            "foam": foam,
            "drops": int(drops),
            "froth_m": froth,
        },
        "damage": dict(
            zip(("loose", "held", "lost_support", "moved"), map(int, damage.groups()))
        ),
        "standing_kg_after_hits": [float(v) for v in rehit.groups()],
        "wall_cuts": wall_cuts(log),
        "settling": settling(log),
        "bridge_clipped_fraction": round(clipped, 4),
        "turn_luma": [round(v, 2) for v in levels],
        "buoyancy": bodies,
        "concrete_drop": concrete_drop(log),
        "rock_support": rock_support(log),
        "surface": {
            "bindings": int(terrain[1]),
            "gravel": int(gravel[1]),
            "bed_contacts": int(bank[1]),
            "relief_cm": [float(terrain[2]), float(terrain[3])],
        },
        "vegetation": {"trees": int(forest[1]), "variants": int(forest[2])},
        "outcrops": dict(
            zip(("instances", "triangles", "blocked_cells"), map(int, rocks.groups()))
        ),
        "tank_luma_change": round(paint_delta, 2),
        "tank_panel_contrast": [round(value, 2) for value in contrast],
        "plume": {"gpu": True, "cd": intensity, "volumes": [int(t[1]) for t in clouds]},
        "hardware_available": hardware,
        "hit_lighting": {"gi": hit_lighting, "reflections": reflected},
    }


def action_takes(folder):
    """Accept only genuine moving, damaging takes from the same scene as play."""
    log = (folder / "run.log").read_text(errors="replace")
    check("RESERVOIR_CUT_REJECTED" not in log, "failed to close a fracture mesh")
    check(
        not re.search(
            r"PIE: Warning: .*Simulate Physics|LogChaos: (Warning|Error):", log
        ),
        "invalid physics operation during capture",
    )
    physics = re.search(
        r"RESERVOIR_PHYSICS substeps=1 max_dt=([\d.]+) count=(\d+) ccd=1", log
    )
    check(
        physics
        and 0 < float(physics[1]) <= 0.004167
        and float(physics[1]) * int(physics[2]) >= 0.06,
        "incomplete collision substepping",
    )
    with (folder / "action.csv").open(newline="") as source:
        rows = [{k: float(v) for k, v in row.items()} for row in csv.DictReader(source)]
    check(len(rows) == sum(ACTION_LENGTHS), "incomplete action telemetry")
    fracture_fields = (
        "wall_added",
        "wall_impacts",
        "wall_small_moved",
        "wall_large_moved",
    )
    check(
        all(k in rows[0] for k in ("below_bed_cm", "wall_moved", *fracture_fields)),
        "missing ground contact or fracture measurements",
    )
    deepest = max(rows, key=lambda r: r["below_bed_cm"])
    # Inspect initial penetration as well. A displacement after the fact
    # must not hide large penetrations from the frame-by-frame check.
    terrain_contacts = [
        float(cm)
        for cm in re.findall(
            r"RESERVOIR_TERRAIN_CONTACT [^\r\n]*?below_cm=([\d.]+)", log
        )
    ]
    check(
        len(terrain_contacts) == log.count("RESERVOIR_TERRAIN_CONTACT ")
        and max(terrain_contacts, default=0) < 20,
        "body under ground before contact resolution",
    )
    check(
        deepest["below_bed_cm"] < 20,
        f"body under ground at frame {deepest['frame']:.0f} by {deepest['below_bed_cm']:.1f} cm",
    )
    groups, distance = [], []
    offset = 0
    for view, length in enumerate(ACTION_LENGTHS):
        take = rows[offset : offset + length]
        groups.append(take)
        for i, row in enumerate(take):
            check(
                row["frame"] == offset + i
                and row["take"] == view
                and all(math.isfinite(v) for v in row.values()),
                f"corrupt action frame {offset + i}",
            )
        first = take[0]
        check(
            not any(
                first[k]
                for k in (
                    "wall_loose",
                    "wall_held",
                    "wood",
                    "concrete",
                    "pushed",
                    "entries",
                    "support_lost",
                    *fracture_fields,
                )
            ),
            f"objects not reset before take {view}",
        )
        if view < 3:
            metres = sum(
                math.hypot(b["x_m"] - a["x_m"], b["z_m"] - a["z_m"])
                for a, b in itertools.pairwise(take)
            )
            check(
                metres > 6 and sum(r["speed_m_s"] > 1 for r in take) > 45,
                f"parked tank in take {view}",
            )
            distance.append(round(metres, 2))
        offset += length
    wall, ram, shore, _, _, rocks = groups[:6]
    for take in (wall, shore):
        fire = [r for r in take if r["shot"]]
        check(
            len(fire) == 1 and fire[0]["speed_m_s"] > 1, "expected a shot on the move"
        )
        check(
            not any(r["moved"] for r in take if r["frame"] <= fire[0]["frame"]),
            "pieces moved before the shot",
        )
    final = wall[-1]
    check(
        min(
            final["wall_loose"],
            final["wall_held"],
            final["support_lost"],
            final["moved"],
        )
        > 0,
        "expected partial wall collapse, bearing loss and moving debris",
    )

    # Compare Chaos' reported masses with the original body, including
    # anchored pieces. A constant but incorrect total must fail too.
    def fractures(model, event="BREAK"):
        return [
            {k: float(v) for k, v in re.findall(r"(\w+)=([\d.]+)", fields)}
            for fields in re.findall(
                rf"RESERVOIR_{event} mesh=SM_{model}_01 ([^\r\n]+)", log
            )
        ]

    walls = fractures("RefFortWall")
    check(len(walls) == 1 and "mass_kg" in walls[0], "missing intact wall mass")
    initial = walls[0]
    pieces, mass = initial["pieces"], initial["mass_kg"]
    broken = [r for r in wall if r["wall_loose"] + r["wall_held"]]
    check(
        broken[0]["frame"] + len(broken) == len(wall)
        and broken[0]["support_lost"] == 0
        and broken[0]["wall_held"] - final["wall_held"] == final["support_lost"],
        "missing delayed wall collapse",
    )
    check(
        mass > 0 and all(abs(r["wall_kg"] - mass) < 1 for r in broken),
        "wall mass changed after fracture",
    )
    check(
        all(
            r["wall_held"] + r["wall_loose"] == pieces + r["wall_added"]
            and 0 <= r["support_lost"] <= r["wall_loose"]
            for r in broken
        )
        and all(
            a["wall_held"] >= b["wall_held"]
            and a["support_lost"] <= b["support_lost"]
            and a["wall_added"] <= b["wall_added"]
            and a["wall_impacts"] <= b["wall_impacts"]
            for a, b in itertools.pairwise(broken)
        ),
        "missing pieces or restored support before reset",
    )
    wall_displacement = max(r["wall_travel_cm"] for r in wall)
    check(
        wall_displacement > 15 and 0 < final["wall_moved"] <= final["wall_loose"],
        "wall marked loose without displacement",
    )
    concrete = fractures("RefBarrier")
    wood = fractures("RefCrate")
    mineral_dust = [
        int(v) for v in re.findall(r"RESERVOIR_MINERAL_HIT soil_sources=(\d+)", log)
    ]
    check(mineral_dust, "no impact on a mineral surface")
    check(
        concrete and wood and all(w["pieces"] > 6 for w in wood),
        "missing broken planks or concrete",
    )
    check(
        all(
            0 < body.get("fill", 1) < 0.72
            and body.get("joints", 0) > body["pieces"]
            and body.get("inclined", 0) > body["joints"] * 0.45
            and body.get("fine", 0) > 0
            and 0 < body["min_kg"] * 20 < body["max_kg"]
            for body in walls + concrete
        ),
        "missing irregular convex debris or inclined fracture surfaces",
    )
    check(
        all(
            min(r["wall_small_moved"], r["wall_large_moved"]) >= 0
            and r["wall_small_moved"] + r["wall_large_moved"]
            <= r["wall_moved"]
            <= r["wall_loose"]
            for r in broken
        )
        and max(r["wall_small_moved"] for r in broken) >= 10
        and max(r["wall_large_moved"] for r in broken) > 0,
        "missing moving chips or heavy debris",
    )
    impacts = fractures("RefFortWall", "REBREAK")
    check(
        len(impacts) == final["wall_impacts"] > 0
        and all(
            i["impact_cm_s"] >= 190
            and i["pieces"] > 1
            and i["mass_kg"] >= 48
            and i.get("rubble") in (0, 1)
            and i.get("seat_cm", -1) >= 0
            for i in impacts
        )
        and sum(i["pieces"] - 1 for i in impacts) == final["wall_added"]
        and broken[0]["wall_impacts"] == 0,
        "missing subsequent impact breakup",
    )
    check(
        any(i["fine"] > 0 and i["rubble"] for i in impacts),
        "no chips from landing on rubble",
    )
    check(
        ram[-1]["pushed"] > 0 and not any(r["shot"] for r in ram),
        "no direct vehicle contact",
    )
    push = max(r["prop_travel_cm"] for r in ram)
    check(push > 15, "vehicle contact did not move a prop")
    peak_wood = max(r["wood_wet"] for r in shore)
    peak_concrete = max(r["concrete_wet"] for r in shore)
    check(
        shore[-1]["entries"] > 0
        and min(peak_wood, peak_concrete) > 0
        and shore[-1]["moved"] > 0,
        "missing physical debris entry",
    )
    return {
        "distance_m": distance,
        "wall": {k: int(final[k]) for k in ("wall_loose", "wall_held", "support_lost")},
        "wall_kg": final["wall_kg"],
        "wall_cut": initial,
        "wall_added": int(final["wall_added"]),
        "wall_impacts": len(impacts),
        "wall_rubble_impacts": sum(int(i["rubble"]) for i in impacts),
        "wall_rebreak_chips": sum(int(i["fine"]) for i in impacts),
        "max_initial_overlap_cm": max(i["seat_cm"] for i in impacts),
        "terrain_contact_count": len(terrain_contacts),
        "max_before_contact_cm": max(terrain_contacts, default=0.0),
        "soil_sources": mineral_dust,
        "wall_cut_frame": int(broken[0]["frame"]),
        "support_lost_frame": int(
            next(r["frame"] for r in broken if r["support_lost"])
        ),
        "first_impact_frame": int(
            next(r["frame"] for r in broken if r["wall_impacts"])
        ),
        "wall_small_moved_peak": int(max(r["wall_small_moved"] for r in broken)),
        "wall_large_moved_peak": int(max(r["wall_large_moved"] for r in broken)),
        "wall_pieces_moved": int(final["wall_moved"]),
        "max_wall_displacement_m": round(wall_displacement / 100, 2),
        "max_prop_displacement_m": round(push / 100, 2),
        "max_shore_displacement_m": round(max(r["travel_cm"] for r in shore) / 100, 2),
        "below_bed_cm": deepest["below_bed_cm"],
        "pushed": int(ram[-1]["pushed"]),
        "entry_events": int(shore[-1]["entries"]),
        "wood_in_water_peak": int(peak_wood),
        "concrete_in_water_peak": int(peak_concrete),
        "shore_contact": shore_contact(log, shore[-1]["concrete_wet"]),
        "rock_damage": rock_damage(log, rocks),
        "bridge_motion": reflection_changes(
            {
                name: [folder / f"film_{i:04d}.png" for i in pair]
                for name, pair in BRIDGE_FRAMES.items()
            }
        ),
        "gate_spray": gate_spray(log),
        "rock_support": rock_support(log),
        "shore_fragments": int(shore[-1]["wood"] + shore[-1]["concrete"]),
    }


def driving_takes(folder, duration):
    """Check motion and framing before comparing sun angles on the same road."""
    with (folder / "drive.csv").open(newline="") as source:
        rows = list(csv.DictReader(source))
    check(len(rows) == len(DRIVE_SUN) * duration, "incomplete driving telemetry")
    for frame, row in enumerate(rows):
        check(
            int(row["frame"]) == frame
            and int(row["weather"]) == DRIVE_SUN[frame // duration],
            f"wrong drive frame or sun at {frame}",
        )
        check(
            all(math.isfinite(float(v)) for v in row.values()), "invalid vehicle pose"
        )
    takes = []
    for start in range(0, len(rows), duration):
        take = rows[start : start + duration]
        path = [(float(r["x_m"]), float(r["z_m"])) for r in take]
        speed = [float(r["speed_m_s"]) for r in take]
        heading = [float(r["yaw_rad"]) for r in take]
        distance = 0.0
        for i, (prev, point) in enumerate(itertools.pairwise(path)):
            step = math.dist(prev, point)
            check(
                step > 0.025 and abs(step * 30 - speed[i + 1]) < 0.25,
                f"stalled or discontinuous drive at {start + i + 1}",
            )
            distance += step
        turn = math.degrees(max(heading) - min(heading))
        check(distance > 50 and turn > 60, "drive did not round the lakeside bend")
        travel = []
        for side in ("left", "right"):
            link = [(float(r[side + "_x_cm"]), float(r[side + "_z_cm"])) for r in take]
            belt = sum(math.dist(a, b) for a, b in itertools.pairwise(link)) * 0.01
            check(abs(belt - distance) < 0.15 * distance, f"{side} track travel")
            travel.append(round(belt, 2))
        takes.append(
            {
                "camera": "rear" if start == 0 else "side",
                "weather": int(take[0]["weather"]),
                "frames": len(take),
                "distance_m": round(distance, 2),
                "speed_kmh": [round(min(speed) * 3.6, 2), round(max(speed) * 3.6, 2)],
                "yaw_span_degrees": round(turn, 2),
                "track_travel_m": travel,
            }
        )
    # The comparison uses actual camera transforms read after vehicle movement.
    camera = (
        "cam_x_cm",
        "cam_y_cm",
        "cam_z_cm",
        "cam_pitch",
        "cam_yaw",
        "cam_roll",
        "fov_deg",
    )
    for i in range(duration):
        rear, noon, sunset = rows[i::duration]
        check(
            all(
                abs(float(rear[k]) - float(side[k])) < 0.001
                for side in (noon, sunset)
                for k in ("x_m", "z_m", "height_m", "yaw_rad", "speed_m_s")
            ),
            "sun comparisons followed different routes",
        )
        check(
            all(abs(float(noon[k]) - float(sunset[k])) < 0.001 for k in camera),
            f"comparison cameras diverged at frame {i}",
        )
    return takes


def summarize(items):
    check(set(items) == set(SERIES), "missing camera series")
    output = {}
    for key in SERIES:
        values = items[key]
        check(
            len(values) == 150
            and all(math.isfinite(t) and 0 < t < 60000 for t in values),
            key,
        )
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
        re.search(
            r"^BACKGROUND samples=[1-9]\d* visible=0 frontmost=0$", log, re.MULTILINE
        ),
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
            and all(
                abs(x - y) < 0.0002 for x, y in zip(view["camera"], target["camera"])
            ),
            "Godot framing " + key,
        )
    for key, values in re.findall(r"^SERIES (\w+) (.*)$", log, re.MULTILINE):
        check(key not in rows, "duplicate series")
        rows[key] = json.loads(values)
    return summarize(rows)


def unreal(folder, scene, mode):
    log = (folder / "run.log").read_text(errors="replace")
    if mode == "play":
        check_play_settings(log)
    check(
        re.search(
            rf"RESERVOIR_PROFILE {mode} rhi=Metal\S* scale=100 vsync=0",
            log,
            re.IGNORECASE,
        ),
        "Metal profile",
    )
    check(f"RESERVOIR_COMPLETE {mode} frames=600 1600x900" in log, "UE completion")
    check(
        re.search(
            r"^BACKGROUND samples=[1-9]\d* visible=0 frontmost=0$", log, re.MULTILINE
        ),
        "UE window audit",
    )
    check(
        "RESERVOIR_OFFSCREEN activation=prohibited" in log,
        "AppKit activation prohibited",
    )
    for key, cfg in SHOTS.items():
        screenshot(folder / f"{key}.png")
        match = re.search(rf"RESERVOIR_VIEW {key} ([\d. -]+)", log)
        check(match, "missing UE camera " + key)
        values = list(map(float, match[1].split()))
        c = scene[cfg]["camera"]
        yaw = -math.degrees(math.atan2(c[6], c[8]))
        pitch = -math.degrees(math.asin(c[7]))
        hfov = 2 * math.degrees(
            math.atan(math.tan(math.radians(scene[cfg]["fov"]) / 2) * 16 / 9)
        )
        expected = [-c[11] * 100, c[9] * 100, c[10] * 100, yaw, pitch, hfov]
        check(
            len(values) == 6
            and all(abs(a - b) < 0.015 for a, b in zip(expected, values)),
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
    summary = {
        "viewport": [1600, 900],
        "scale": 1,
        "warmup": 90,
        "results": results,
    }
    if set(results) == {"godot", "lumen", "screen"}:
        summary["change_in_median_frame_time_pct"] = {
            name: {
                key: round(
                    100
                    * (
                        results[name][key]["median_ms"]
                        / results["godot"][key]["median_ms"]
                        - 1
                    ),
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
