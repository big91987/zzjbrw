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
PLAY_SCALE = 75
VIEWS = (
    "opening",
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
)


def check(condition, name):
    if not condition:
        raise ValueError(f"Invalid benchmark: {name}")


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
        header and header[:3] == (width, height, 8) and header[3] in (2, 6) and header[6] == 0,
        f"{path} viewport",
    )
    raw = zlib.decompress(pixels)
    check(len(raw) == (1 + width * (4 if header[3] == 6 else 3)) * height, "PNG data")
    check(len(set(raw[::193])) > 32, "image lacks scene detail")


def water_shadows(folder):
    """Check the near water in the lower left of both fixed shoreline views."""
    from PIL import Image, ImageStat

    results = {}
    for name, area in (
        ("01_water_sunset", (65, 750, 301, 865)),
        ("02_water_noon", (65, 603, 527, 687)),
    ):
        path = folder / (name + ".png")
        screenshot(path)
        with Image.open(path) as image:
            luma = ImageStat.Stat(image.crop(area).convert("L"))
        mean, deviation = luma.mean[0], luma.stddev[0]
        # The opaque mirror averaged 20 and 22 here in the actual 75% player viewport.
        check(
            25 < mean < 240 and deviation > 1.5,
            f"{name} clipped or flat water (luma {mean:.1f}, deviation {deviation:.1f})",
        )
        results[name] = {"luma": round(mean, 2), "deviation": round(deviation, 2)}
    return results


def check_play_settings(log, *, switches=False):
    check("UpdatePlanarReflectionContents_RenderThread" not in log, "planar capture still running")
    modes = re.findall(r"RESERVOIR_HWRT supported=([01]) requested=([01]) enabled=([01])", log)
    check(modes, "missing ray tracing capabilities")
    supported = modes[0][0]
    expected_modes = [(supported, "1", supported)]
    if switches:
        expected_modes += [(supported, "0", "0"), (supported, "1", supported)]
    check(modes == expected_modes, "hardware ray tracing selection or recovery")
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
        ("r.ScreenPercentage", PLAY_SCALE),
    ):
        check(f'{setting} = "{expected}"' in log, setting)
    return supported == "1"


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


def visuals(folder, log):
    """Sanity checks for real viewport captures. Appearance still needs human review."""
    from PIL import Image, ImageStat

    hardware = check_play_settings(log, switches=True)
    # A water draw alone is insufficient. The old material drew the lake, too,
    # but skipped the single-layer Lumen reflection pass.
    check("GPU Profile for Frame" in log and "SLW::LumenReflections" in log, "water GPU pass")
    hit_lighting = bool(re.search(r"\bHardwareRayTracingRGS hit-lighting\b", log))
    water_trace = log.split("SLW::LumenReflections", 1)[1].split("SLW::Composite", 1)[0]
    reflected = "ReflectionHardwareRayTracingRGS hit-lighting" in water_trace
    check(hit_lighting == hardware and reflected == hardware, "Lumen GI and reflection GPU passes")
    check(
        re.search(r"^BACKGROUND samples=[1-9]\d* visible=0 frontmost=0$", log, re.MULTILINE),
        "viewport window audit",
    )
    check("RESERVOIR_OFFSCREEN activation=prohibited" in log, "AppKit activation prohibited")
    check("RESERVOIR_WAVE_FILTER aniso_linear=1" in log, "anisotropic linear wave filter")
    check(f"RESERVOIR_VERIFY_COMPLETE shots={len(VIEWS)} 1600x900" in log, "capture count")
    for name in VIEWS:
        screenshot(folder / f"{name}.png")
    water = water_shadows(folder)
    dynamics = re.search(
        r"RESERVOIR_WAVES fields=1 mips=(\d+),(\d+) gate=1 wet=1 "
        r"flow=([\d.]+) current=(-?[\d.]+) foam=([\d.]+) spray=(\d+)",
        log,
    )
    check(dynamics is not None, "missing live wind or spillway field")
    mips, fine, flow, current, foam, drops = map(float, dynamics.groups())
    check((mips, fine) == (9, 8), "incomplete spectral filtering")
    check(flow > 0 and current < 0 and 0 < foam <= 1 and drops > 0, "inactive spillway")
    sun = {
        int(i): {"solar_hours": float(t), "elevation": float(e), "azimuth": float(a)}
        for i, t, e, a in re.findall(
            r"RESERVOIR_SUN weather=(\d+) hours=([\d.]+) elevation=(-?[\d.]+) azimuth=([\d.]+)", log
        )
    }
    check(sun.keys() == {0, 1, 2}, "missing physical sky measurements")
    check(
        0 < sun[2]["elevation"] < sun[0]["elevation"] < sun[1]["elevation"] < 90,
        "invalid sun elevation",
    )
    check(
        0 < sun[2]["azimuth"] < 180 < sun[1]["azimuth"] < sun[0]["azimuth"] < 360,
        "sun not tracking the valley from east to west",
    )
    forest = re.search(r"RESERVOIR_HIGH_FOREST instances=(\d+)", log)
    plants = re.search(r"RESERVOIR_GROUND_COVER weeds=(\d+) nettles=(\d+) branches=(\d+)", log)
    check(
        forest and int(forest[1]) and plants and all(map(int, plants.groups())),
        "missing ground cover",
    )
    terrain = re.search(
        r"RESERVOIR_SURFACE soil=1 materials=(\d+) min_cm=(-?[\d.]+) max_cm=(-?[\d.]+)", log
    )
    check(
        terrain and int(terrain[1]) > 1 and float(terrain[3]) - float(terrain[2]) > 0.05,
        "cooked terrain and wet film",
    )
    check(
        re.findall(r"RESERVOIR_BEAM frame=(\d+) active=(\d+)", log) == [("275", "1"), ("284", "0")],
        "beam trigger or release failed",
    )
    clouds = re.findall(r"RESERVOIR_PLUME frame=(\d+) volumes=(\d+) hot=(\d+) cd=([\d.]+)", log)
    check(
        [int(t[0]) for t in clouds] == [115, 126, 158] and all(int(t[1]) for t in clouds),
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
            # Unobstructed water between the tank and the right stone tower.
            lake = image.crop((938, 368, 1022, 418)).convert("L")
            levels.append(ImageStat.Stat(lake).mean[0])
    check(abs(levels[1] - levels[0]) < 35, f"turn brightness jump {levels}")
    return {
        "water": water,
        "sun": [sun[k] for k in sorted(sun)],
        "wind_mips": [int(mips), int(fine)],
        "spillway": {"m3_s": flow, "speed_m_s": -current, "foam": foam, "drops": int(drops)},
        "bridge_clipped_fraction": round(clipped, 4),
        "turn_luma": [round(v, 2) for v in levels],
        "buoyancy": bodies,
        "surface": {
            "bindings": int(terrain[1]),
            "relief_cm": [float(terrain[2]), float(terrain[3])],
        },
        "vegetation": dict(
            zip(("trees", "weeds", "nettles", "branches"), map(int, (forest[1], *plants.groups())))
        ),
        "plume": {"gpu": True, "cd": intensity, "volumes": [int(t[1]) for t in clouds]},
        "hardware_available": hardware,
        "hit_lighting": {"gi": hit_lighting, "reflections": reflected},
    }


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
    if mode == "play":
        check_play_settings(log)
    scale = PLAY_SCALE if mode == "play" else 100
    check(
        re.search(
            rf"RESERVOIR_PROFILE {mode} rhi=Metal\S* scale={scale} vsync=0", log, re.IGNORECASE
        ),
        "Metal profile",
    )
    check(f"RESERVOIR_COMPLETE {mode} frames=600 1600x900" in log, "UE completion")
    check(
        re.search(r"^BACKGROUND samples=[1-9]\d* visible=0 frontmost=0$", log, re.MULTILINE),
        "UE window audit",
    )
    check("RESERVOIR_OFFSCREEN activation=prohibited" in log, "AppKit activation prohibited")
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


def report(folder, results, scale=1):
    # A single-engine result contains no comparison or estimate.
    summary = {"viewport": [1600, 900], "scale": scale, "warmup": 90, "results": results}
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
