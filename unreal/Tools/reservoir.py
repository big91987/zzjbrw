#!/usr/bin/env python3
"""Build, validate or run the independent Reservoir vertical slice on Apple Silicon."""

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
ROOT = PROJECT.parent
sys.path[:0] = [str(ROOT / "tools"), str(PROJECT / "Tests")]
import check_world as world
import study
import validate

UPROJECT = PROJECT / "Reservoir.uproject"
CODE = PROJECT / "Tools/export_reservoir.gd"
DEFAULT_APP = ROOT / "versions/0.9.13/RedWolf.app"
ART = PROJECT / "SourceArt"
DATA = PROJECT / "Content/ReservoirData"
SAVED = PROJECT / "Saved"
BAKED = PROJECT / "Content/Reservoir"
STUDIES = SAVED / "Studies"
STREAMS = ("scene.json", "hunter.bin", "ground.bin", "placements.bin")
INPUTS = ("geometry.bin", "materials.json")
CLEAN = re.compile(r"^BACKGROUND samples=[1-9]\d* visible=0 frontmost=0$", re.MULTILINE)


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def dump(path, obj):
    path.write_text(
        json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )


def observer(folder):
    exe = folder / "window_check"
    subprocess.run(["swiftc", ROOT / "tools/window_check.swift", "-o", exe], check=True)
    return exe


def godot(args, log, export, audit):
    name = "export" if export else "reference"
    release = None if args.source else world.application_files(args.app)
    target = log.resolve()
    if not world.MAC_EDITOR.is_file():
        raise ValueError(f"Godot 4.7.2 missing at {world.MAC_EDITOR}. See tools/macos.py.")
    flags = [*world.camera_flags(), "--disable-vsync", "--resolution", "1600x900"]
    if export:
        flags += ["--fixed-fps", "60"]
    flags += [
        "--script",
        str(CODE),
        "--",
        f"--out={target}",
        f"--shot-dir={target / 'shots' / name}",
    ]
    if not export:
        flags += ["--reference"]
    if not world.run(world.MAC_EDITOR, target, name, flags, "errors=0", 420, audit, release):
        raise ValueError(f"See {target / (name + '.log')}")
    return digest(release[1]) if release else "development"


def replace_generated(stage, pairs):
    # Only replace the two generated stream directories, never hand-edited assets.
    for src, dst in pairs:
        if (
            dst.is_symlink()
            or dst.exists()
            and (
                not dst.is_dir()
                or {p.name for p in dst.iterdir()} - {p.name for p in src.iterdir()}
            )
        ):
            raise ValueError(f"Unexpected files in {dst}. Move them out before importing.")
    previous, installed = [], []
    try:
        for src, dst in pairs:
            dst.parent.mkdir(parents=True, exist_ok=True)
            if dst.exists():
                backup = stage / ("old-" + dst.name)
                dst.rename(backup)
                previous.append((backup, dst))
            src.rename(dst)
            installed.append((src, dst))
    except BaseException:
        for src, dst in reversed(installed):
            dst.rename(src)
        for src, dst in reversed(previous):
            src.rename(dst)
        raise


def prepare(args):
    SAVED.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=SAVED, prefix="Prepare-") as temp:
        stage = Path(temp)
        try:
            source = godot(args, stage, True, observer(stage))
        finally:
            if (stage / "export.log").exists():
                shutil.copyfile(stage / "export.log", SAVED / "export.log")
        textures = validate.validate(stage, stage)
        record = {
            "pack": source,
            "exporter": digest(CODE),
            "streams": {name: digest(stage / name) for name in (*STREAMS, *INPUTS)},
            "textures": {name: digest(validate.ASSETS / name) for name in textures},
        }
        art, data = stage / ART.name, stage / DATA.name
        art.mkdir()
        data.mkdir()
        dump(art / "source.json", record)
        for name in STREAMS + INPUTS:
            (stage / name).rename((data if name in STREAMS else art) / name)
        replace_generated(stage, [(art, ART), (data, DATA)])
        print("Prepared", ART, "and", DATA)


def verify():
    record = validate.read_json(ART / "source.json")
    if record["exporter"] != digest(CODE):
        raise ValueError("Exporter changed. Re-run prepare.")
    for name in STREAMS + INPUTS:
        path = (DATA if name in STREAMS else ART) / name
        if record["streams"][name] != digest(path):
            raise ValueError(f"Stream changed. Re-run prepare for {name}")
    paths = validate.validate(ART, DATA)
    for name in paths:
        if digest(validate.ASSETS / name) != record["textures"][name]:
            raise ValueError("Source texture changed. Re-run prepare for " + name)
    print("Verified", len(paths), "textures and all scene streams", flush=True)
    return record


def find_engine(roots, required):
    problems = []
    for path in roots:
        folder = path if path.name == "Engine" else path / "Engine"
        if any((folder.parent / ".egstore/Pending").glob("*.manifest")):
            problems.append(
                f"UE {required} install pending in Epic Games Launcher at {folder.parent}"
            )
            continue
        version = folder / "Build/Build.version"
        if version.is_file():
            v = validate.read_json(version)
            installed = f"{v['MajorVersion']}.{v['MinorVersion']}"
            if installed == required:
                return folder.resolve(), f"{installed}.{v['PatchVersion']}"
            problems.append(f"UE {installed} at {folder.parent}, project requires UE {required}")
    if problems:
        raise ValueError("\n".join(problems))
    raise ValueError(f"UE {required} not found. Set UE_ROOT to the UE_{required} folder.")


def doctor():
    env = dict(os.environ)
    required = validate.read_json(UPROJECT)["EngineAssociation"]
    candidates = [
        Path("/Users/Shared/Epic Games") / f"UE_{required}",
        Path.home() / "Epic Games" / f"UE_{required}",
        Path("/Applications/Epic Games") / f"UE_{required}",
        Path("/Users/Shared/UnrealEngine") / required,
    ]
    if env.get("UE_ROOT"):
        candidates = [Path(env["UE_ROOT"]).expanduser()]
    errors = []
    try:
        engine, engine_version = find_engine(candidates, required)
    except ValueError as exc:
        errors.append(str(exc))
    else:
        print(f"UE {engine_version}    {engine}")
        for path in [
            "Build/BatchFiles/Mac/Build.sh",
            "Build/BatchFiles/RunUAT.sh",
            "Binaries/Mac/UnrealEditor-Cmd",
        ]:
            if not os.access(engine / path, os.X_OK):
                errors.append("Missing " + str(engine / path))
    devs = []
    if env.get("DEVELOPER_DIR"):
        devs.append(Path(env["DEVELOPER_DIR"]).expanduser())
    else:
        for folder in [Path("/Applications"), Path.home() / "Applications"]:
            devs += list(folder.glob("Xcode*.app"))
        selected = subprocess.run(
            ["xcode-select", "-p"], capture_output=True, text=True, check=False
        )
        if selected.returncode == 0:
            devs.append(Path(selected.stdout.strip()))
    supported = []
    for dev in devs:
        if dev.suffix == ".app":
            dev /= "Contents/Developer"
        exe = dev / "usr/bin/xcodebuild"
        if not exe.is_file():
            continue
        r = subprocess.run(
            [exe, "-version"],
            env={**env, "DEVELOPER_DIR": str(dev)},
            capture_output=True,
            text=True,
            check=False,
        )
        m = re.match(r"Xcode (\d+)\.(\d+)(?:\.(\d+))?", r.stdout)
        if m:
            numbers = tuple(int(n or 0) for n in m.groups())
            if numbers[:2] >= (26, 0) and numbers[:2] != (26, 4):
                supported.append((numbers == (26, 1, 1), numbers, m[0], dev))
    if not supported:
        if Path("/Applications/Xcode.appdownload").exists():
            errors.append("Xcode download in progress in the Mac App Store.")
        else:
            errors.append("No suitable full Xcode detected. Epic recommends Xcode 26.1.1.")
    else:
        _, _, version, dev = max(supported)
        env["DEVELOPER_DIR"] = str(dev)
        print(version, "   ", dev)
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "test.metal"
            src.write_text("#include <metal_stdlib>\nkernel void check_toolchain() {}\n")
            for cmd in [
                ["xcodebuild", "-checkFirstLaunchStatus"],
                [
                    "xcrun",
                    "--sdk",
                    "macosx",
                    "metal",
                    "-c",
                    str(src),
                    "-o",
                    str(src.with_suffix(".air")),
                ],
                [
                    "xcrun",
                    "--sdk",
                    "macosx",
                    "metallib",
                    str(src.with_suffix(".air")),
                    "-o",
                    str(src.with_suffix(".metallib")),
                ],
            ]:
                r = subprocess.run(cmd, capture_output=True, text=True, env=env, check=False)
                if r.returncode:
                    errors.append(
                        f"Failed {' '.join(cmd[:4])}. Check Xcode first launch and Metal Toolchain. "
                        + (r.stderr or r.stdout).strip()[:320]
                    )
                    break
    print(f"Free disk    {shutil.disk_usage(PROJECT).free / 2**30:.1f} GiB")
    print("Source data ", "prepared" if (ART / "source.json").is_file() else "run prepare")
    if errors:
        raise ValueError("\n".join(errors))
    return engine, env


def command(argv, log, env, marker=None, timeout=7200, audit=None):
    print(f"{log.stem} …  {log}", flush=True)
    launch = ["/usr/sbin/taskpolicy", "-c", "utility", "/usr/bin/nice", "-n", "14", *argv]
    with log.open("wb") as f:
        rc = world.execute(launch, f, timeout, audit, PROJECT, env)
    text = log.read_text(errors="replace")
    if audit and not CLEAN.search(text):
        raise ValueError("Missing background audit. See " + str(log))
    trouble = re.search(
        r"RESERVOIR_FAILED|Log(?:Material|ShaderCompilers|Shaders).*?(?:Failed to compile|Default Material will be used)"
        r"|Log\w+:\s+(?:Fatal|Error):|Fatal error:|Shader compilation failures? are Fatal",
        text,
        re.IGNORECASE,
    )
    if rc or trouble or (marker and marker not in text):
        raise ValueError(f"{log.stem} failed ({rc}). See {log}")
    return text


def input_fingerprint():
    # Never run an older app against a recently updated manifest or shader.
    files = [UPROJECT, ART / "source.json"]
    for subdir in ["Config", "Shaders", "Source"]:
        files += sorted(
            p for p in (PROJECT / subdir).rglob("*") if p.is_file() and not p.name.startswith(".")
        )
    return {str(p.relative_to(PROJECT)): digest(p) for p in files}


def art_inventory(scene):
    catalog = validate.read_json(ART / "materials.json")
    ids = [model["id"] for model in scene["models"]]
    gear = {p["rigid"] for p in scene["hunter"]["parts"] if "rigid" in p}
    ids += [f"Gear_{j:02d}" for j in sorted(gear)]
    ids += ["CannonShell", "AtmMissile", "BrassCase"]
    types = {m["type"] for m in catalog.values()}
    textures = {
        t.replace("/", "_").replace(".", "_")
        for m in catalog.values()
        for t in m["textures"].values()
    } | {
        "textures_chipped_concrete_albedo_jpg",
        "textures_chipped_concrete_normal_jpg",
        "textures_chipped_concrete_roughness_jpg",
        "textures_rust_coarse_01_roughness_jpg",
        "WaterWaveN",
        "WaterNoise",
        "BlastVolume",
    }
    paths = {f"Meshes/SM_{n}.uasset" for n in ids} | {f"Materials/MI_{n}.uasset" for n in catalog}
    paths |= {f"Materials/M_{n}.uasset" for n in types} | {
        "Materials/M_Glow.uasset",
        "Materials/M_GlowAdd.uasset",
        "Materials/M_Decal.uasset",
        "Materials/M_TargetTriplanar.uasset",
        "Materials/M_BlastCloud.uasset",
        "Materials/M_MuzzleStar.uasset",
        "Materials/M_SmokePlume.uasset",
        "Materials/M_CraterDecal.uasset",
        "Materials/M_Ordnance.uasset",
    } | {
        f"Textures/T_{n}.uasset" for n in textures
    }
    return paths, f"RESERVOIR_BAKED models={len(ids)} materials={len(catalog)}"


def build(engine, env, scene):
    folder = SAVED / "Builds" / datetime.now(timezone.utc).astimezone().strftime("%Y%m%d-%H%M%S")
    folder.mkdir(parents=True)
    batches = engine / "Build/BatchFiles"
    project = "-project=" + str(UPROJECT)
    command(
        [
            batches / "Mac/Build.sh",
            "ReservoirEditor",
            "Mac",
            "Development",
            project,
            "-WaitMutex",
            "-architecture=arm64",
            "-MaxParallelActions=4",
        ],
        folder / "compile.log",
        env,
    )
    # Isolate the whole bake. A failed import cannot replace the previous assets or app.
    expected, marker = art_inventory(scene)
    if BAKED.is_symlink():
        raise ValueError("The generated asset directory cannot be a link")
    backup = folder / "previous"
    if BAKED.exists():
        extra = [
            p
            for p in BAKED.rglob("*")
            if p.is_file() and p.name != ".DS_Store" and str(p.relative_to(BAKED)) not in expected
        ]
        if extra:
            raise ValueError(f"Unexpected files in the bake directory, starting with {extra[0]}.")
        BAKED.rename(backup)
    try:
        editor = engine / "Binaries/Mac/UnrealEditor-Cmd"
        command(
            [
                editor,
                UPROJECT,
                "-run=ReservoirBake",
                "-unattended",
                "-NullRHI",
                "-NoSplash",
                "-NoSound",
                "-NoP4",
                "-stdout",
                "-FullStdOutLogOutput",
                "-NoAssetRegistryCache",
            ],
            folder / "bake.log",
            env,
            marker,
            audit=observer(folder),
        )
        for asset in sorted(expected):
            if not (BAKED / asset).is_file() or (BAKED / asset).stat().st_size < 128:
                raise ValueError("Missing generated asset " + asset)
        archive = folder / "Archive"
        command(
            [
                batches / "RunUAT.sh",
                "BuildCookRun",
                project,
                "-platform=Mac",
                "-architecture=arm64",
                "-clientconfig=Development",
                "-noP4",
                "-unattended",
                "-skipbuildeditor",
                "-nocompileeditor",
                "-build",
                "-cook",
                "-stage",
                "-package",
                "-pak",
                "-archive",
                "-archivedirectory=" + str(archive),
                "-AdditionalCookerOptions=-NoSplash -NoSound -unattended",
            ],
            folder / "package.log",
            env,
            timeout=14400,
        )
        executables = [
            p
            for p in archive.rglob("Reservoir.app/Contents/MacOS/Reservoir")
            if os.access(p, os.X_OK)
        ]
        if len(executables) != 1:
            raise ValueError(f"Cannot find the packaged executable in {archive}")
        exe = executables[0]
        state = folder / "built.json"
        dump(state, {"application": str(exe.relative_to(SAVED)), "inputs": input_fingerprint()})
        shutil.copyfile(state, SAVED / "built.tmp")
        (SAVED / "built.tmp").replace(SAVED / "built.json")
        print(f"Packaged {len(expected)} native assets. Application {exe.parents[2]}")
        return exe
    except BaseException:
        if BAKED.is_dir():
            BAKED.rename(folder / "incomplete")
        if backup.exists():
            backup.rename(BAKED)
        raise


def packaged():
    manifest = SAVED / "built.json"
    if manifest.exists():
        state = validate.read_json(manifest)
        exe = (SAVED / state["application"]).resolve()
        if (
            SAVED.resolve() in exe.parents
            and exe.name == "Reservoir"
            and os.access(exe, os.X_OK)
            and state["inputs"] == input_fingerprint()
        ):
            return exe
    return None


def run_action(args):
    if args.action == "build":
        installation = doctor()
    record = verify()
    scene = validate.read_json(DATA / "scene.json")
    if args.action == "build":
        build(*installation, scene)
        return
    if args.action in ("play", "compare"):
        exe = packaged()
        if not exe:
            if args.action == "play":
                raise ValueError("No current packaged application. Run build first.")
            exe = build(*doctor(), scene)
        if args.action == "play":
            subprocess.run(["/usr/bin/open", "-n", str(exe.parents[2])], check=True)
            return
    folder = STUDIES / datetime.now(timezone.utc).astimezone().strftime("%Y%m%d-%H%M%S")
    folder.mkdir(parents=True)
    audit = observer(folder)
    try:
        source = godot(args, folder, False, audit)
        if source != record["pack"]:
            raise ValueError("Reference differs from the source used for prepare")
        measurements = {"godot": study.reference(folder, scene)}
        dump(
            folder / "inputs.json",
            {
                "pack": source,
                "geometry": record["streams"]["geometry.bin"],
                "scene": record["streams"]["scene.json"],
                "project": input_fingerprint(),
            },
        )
        study.report(folder, measurements)
        if args.action == "compare":
            for mode in ["screen", "lumen"]:
                dest = folder / mode
                dest.mkdir()
                command(
                    [
                        exe,
                        "-game",
                        "-RenderOffscreen",
                        "-NoVSync",
                        "-NoSplash",
                        "-NoSound",
                        "-NoScreenMessages",
                        "-unattended",
                        "-windowed",
                        "-ForceRes",
                        "-ResX=1600",
                        "-ResY=900",
                        "-stdout",
                        "-FullStdOutLogOutput",
                        "-RWBenchmark=" + mode,
                        f'-RWStudyDir="{dest}"',
                    ],
                    dest / "run.log",
                    os.environ.copy(),
                    "RESERVOIR_COMPLETE",
                    timeout=1800,
                    audit=audit,
                )
                measurements[mode] = study.unreal(dest, scene, mode)
            study.report(folder, measurements)
    finally:
        audit.unlink(missing_ok=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "action", choices=["doctor", "prepare", "verify", "reference", "build", "play", "compare"]
    )
    src = p.add_mutually_exclusive_group()
    src.add_argument(
        "--app", type=Path, default=DEFAULT_APP, help="signed RedWolf.app, default 0.9.13"
    )
    src.add_argument(
        "--source", action="store_true", help="use pre-imported Godot development sources"
    )
    args = p.parse_args()
    if args.action == "prepare":
        prepare(args)
    elif args.action == "verify":
        verify()
    elif args.action == "doctor":
        doctor()
    else:
        run_action(args)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        print("Reservoir:", exc, file=sys.stderr)
        sys.exit(1)
