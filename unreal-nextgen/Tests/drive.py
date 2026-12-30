"""Exercise the same motion, height, track and skin code the UE module builds."""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
SRC = PROJECT / "Source/Reservoir/Private"


def run(data):
    doc = json.loads((data / "scene.json").read_text())
    s, hero = doc["scout"], doc["hunter"]
    if s["axles"] != 6:
        raise ValueError("Incompatible Scout suspension")
    params = [s["spawn"][9], s["spawn"][11]]
    params += [
        s[k]
        for k in (
            "yaw",
            "viewYaw",
            "pitch",
            "cruise",
            "reverse",
            "boost",
            "length",
            "halfGauge",
            "radius",
            "wheelRadius",
            "height",
            "shoes",
        )
    ]
    params.extend([hero["channels"], len(hero["parts"])])
    for part in hero["parts"]:
        params.extend(
            [
                part["offset"],
                part["vertices"],
                part["indices"],
                part.get("rigid", -1),
                part.get("joints", 0),
                part.get("weights", 0),
                part.get("blink", 0),
            ]
        )
    params.append(len(hero["clips"]))
    for name, c in hero["clips"].items():
        params.extend([name, c["offset"], c["frames"], c["time"]])
    with tempfile.TemporaryDirectory() as folder:
        exe = Path(folder) / "drive"
        subprocess.run(
            [
                os.environ.get("CXX", "clang++"),
                "-std=c++20",
                "-Werror",
                "-Wall",
                "-Wextra",
                "-O2",
                "-I",
                SRC,
                "-I",
                SRC.parent / "Public",
                SRC / "RidgeMotion.cpp",
                SRC / "RidgeLake.cpp",
                SRC / "RidgeWind.cpp",
                SRC / "RidgeSpillway.cpp",
                SRC / "RidgePlunge.cpp",
                SRC / "RidgeLiquidSurface.cpp",
                *(["-framework", "Accelerate"] if sys.platform == "darwin" else []),
                SRC / "RidgePlume.cpp",
                Path(__file__).with_suffix(".cpp"),
                "-o",
                exe,
            ],
            check=True,
        )
        subprocess.run(
            [exe, data], input=" ".join(map(str, params)), text=True, check=True
        )


if __name__ == "__main__":
    run(Path(sys.argv[1]) if len(sys.argv) > 1 else PROJECT / "Content/ReservoirData")
