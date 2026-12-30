"""Validate both sides of the bake using the same geometry reader as the editor."""

import json
import math
import os
import re
import struct
import subprocess
import tempfile
from collections import Counter
from pathlib import Path

import drive

PROJECT = Path(__file__).resolve().parents[1]
ASSETS = PROJECT.parent / "godot/assets"
REQUIRED = {
    "Watershed",
    "Horizon",
    "Lake",
    "Sky",
    "Works_01",
    "Turbine_01",
    "Spillway_01",
    "Causeway_01",
    "Tread",
    "Wheel",
    "ScoutChassis",
    "ScoutTurret",
    "ScoutG88",
}


def require(test, message):
    if not test:
        raise ValueError(message)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def check_surface_maps(materials):
    # These channels describe the objects and are independent of direct light.
    required = {
        "Armor": {"Dust", "Grain", "Oxide", "Wash", "PlateN"},
        "Leaves": {"Diffuse", "Cutout"},
        "Grass": {"Blade", "BladeN"},
        "Patina": {"Diffuse", "NormalMap", "Worn", "Rust", "Grain"},
        "Bedrock": {"Diffuse", "NormalMap", "ARM", "Talus", "Strata", "Fissure"},
    }
    for key, material in materials.items():
        missing = required.get(material["type"], set()) - material["textures"].keys()
        require(not missing, f"{key} missing surface channels {sorted(missing)}")
    missing = required.keys() - {m["type"] for m in materials.values()}
    require(not missing, f"Missing surface families {sorted(missing)}")


def validate(art, data):
    scene = read_json(data / "scene.json")
    materials = read_json(art / "materials.json")
    require(scene["format"] == 1, "Unrecognized scene format")
    models = scene["models"]
    ids = {m["id"].casefold() for m in models}
    require(
        len(models) == len(ids) and {name.casefold() for name in REQUIRED} <= ids,
        "Missing landmark or duplicate mesh name",
    )
    used = set()
    totals = Counter()
    values = [len(models)]
    placements = (data / "placements.bin").read_bytes()
    trees = set()
    for model in models:
        name = model["id"]
        require(re.fullmatch("[a-zA-Z0-9_]+", name), "Invalid mesh name")
        count = model.get("count", 0)
        role = model["role"]
        if role == "spill":
            flow = model.get("flow", {})
            require(
                count == 1
                and all(
                    math.isfinite(flow.get(k, 0)) and 0 < flow.get(k, 0) <= limit
                    for k, limit in (
                        ("speed", 10),
                        ("drop", 4.8),
                        ("depth", 2),
                        ("span", 20),
                    )
                ),
                "Missing or invalid spillway discharge. Re-export the survey.",
            )
        if role in ("building", "glazing"):
            for part in model["parts"]:
                is_glass = materials[part["material"]]["type"] == "Glass"
                require(
                    is_glass == (role == "glazing"),
                    "Opaque structure mixed with glazing",
                )
        totals[role] += count
        offset = model.get("poses", 0)
        if role == "tree":
            for i in range(count):
                x, _, z = struct.unpack_from("<3f", placements, offset + i * 48 + 36)
                trees.add((round(x, 1), round(z, 1)))
        if not count:
            require(
                role in ("body", "gun", "turret", "shoe", "wheel"),
                "Missing placements for " + name,
            )
            if role not in ("shoe", "wheel"):
                require(
                    len(model["mount"]) == 12
                    and all(map(math.isfinite, model["mount"])),
                    "Broken socket",
                )
        values += [name, offset, count, len(model["parts"])]
        for s in model["parts"]:
            used.add(s["material"])
            values.extend(
                [
                    s["offset"],
                    s["vertices"],
                    s["indices"],
                    materials[s["material"]]["type"],
                ]
            )
    require(
        {(-148, 12), (-112, 2), (-106, 10), (-115, 22)} <= trees,
        "Missing opening trees",
    )
    require(
        totals["tree"] >= 400 and totals["grass"] >= 35000 and totals["rock"] >= 3000,
        "Incomplete foliage",
    )
    hunter = scene["hunter"]
    require(
        set(hunter["clips"])
        == {"Idle_Loop", "Walk_Loop", "Jog_Fwd_Loop", "Sprint_Loop"},
        "Missing foot animation",
    )
    used.update(s["material"] for s in hunter["parts"])
    require(used == set(materials), "Unbound or missing material")
    check_surface_maps(materials)
    textures = set()
    for key, m in materials.items():
        require(
            re.fullmatch("[a-zA-Z0-9_]+", key) and key.startswith(m["type"] + "_"),
            "Invalid material ID",
        )
        for value in m["textures"].values():
            p = (ASSETS / value).resolve()
            require(
                ASSETS in p.parents and p.is_file() and p.stat().st_size > 0,
                "Missing texture " + value,
            )
            textures.add(value)
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp) / "geometry"
        subprocess.run(
            [
                os.environ.get("CXX", "clang++"),
                "-std=c++20",
                "-Wall",
                "-Wextra",
                "-Werror",
                "-O2",
                "-I",
                PROJECT / "Source/Reservoir/Public",
                Path(__file__).with_name("geometry.cpp"),
                "-o",
                exe,
            ],
            check=True,
        )
        subprocess.run(
            [exe, art, data], input=" ".join(map(str, values)), text=True, check=True
        )
    print(
        f"ART materials={len(materials)} textures={len(textures)} trees={totals['tree']} "
        f"grass={totals['grass']} static_rocks={totals['rock']}",
        flush=True,
    )
    drive.run(data)
    return sorted(textures)


if __name__ == "__main__":
    validate(PROJECT / "SourceArt", PROJECT / "Content/ReservoirData")
