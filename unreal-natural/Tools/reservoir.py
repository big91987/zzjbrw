#!/usr/bin/env python3
"""Build, validate or run the independent Reservoir Natural vertical slice on Apple Silicon."""

import argparse
import hashlib
import json
import os
import plistlib
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import uuid
import zlib
from datetime import datetime, timezone
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
ROOT = PROJECT.parent
sys.path[:0] = [str(ROOT / "tools"), str(PROJECT / "Tests")]
import check_world as world
import study
import validate

UPROJECT = PROJECT / "ReservoirNatural.uproject"
CODE = PROJECT / "Tools/export_reservoir.gd"
DEFAULT_APP = ROOT / "versions/0.9.13/RedWolf.app"
ART = PROJECT / "SourceArt"
SURVEY = PROJECT / "Survey/Range.bin"
DATA = PROJECT / "Content/ReservoirData"
SAVED = PROJECT / "Saved"
BAKED = PROJECT / "Content/Reservoir"
BAKED_LIST = SAVED / "baked-files.json"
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
    subprocess.run(["swiftc", PROJECT / "Tools/window_check.swift", "-o", exe], check=True)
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


def survey_site(path):
    data = path.read_bytes()
    fmt = struct.Struct("<4sII5f")
    if len(data) < fmt.size + 4:
        raise ValueError("Missing survey header")
    tag, columns, rings, edge, radius, latitude, heading, altitude = fmt.unpack_from(data)
    if (
        tag != b"DEM1"
        or not 4 <= columns <= 16384
        or not 1 <= rings <= 4096
        or not 0 < edge < radius
        or not -90 <= latitude <= 90
        or not -180 <= heading <= 180
        or not -500 < altitude < 9000
        or len(data) != fmt.size + 2 * columns * rings + 4
        or struct.unpack_from("<I", data, len(data) - 4)[0] != zlib.crc32(data[:-4])
    ):
        raise ValueError("Damaged survey or unsupported format")
    return {"latitude": latitude, "heading": heading, "altitude": altitude}


def prepare(args):
    site = survey_site(SURVEY)
    SAVED.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=SAVED, prefix="Prepare-") as temp:
        stage = Path(temp)
        try:
            source = godot(args, stage, True, observer(stage))
        finally:
            if (stage / "export.log").exists():
                shutil.copyfile(stage / "export.log", SAVED / "export.log")
        scene = validate.read_json(stage / "scene.json")
        scene["site"] = site
        dump(stage / "scene.json", scene)
        textures = validate.validate(stage, stage)
        record = {
            "pack": source,
            "exporter": digest(CODE),
            "survey": digest(SURVEY),
            "streams": {name: digest(stage / name) for name in (*STREAMS, *INPUTS)},
            "textures": {name: digest(validate.ASSETS / name) for name in textures},
        }
        art, data = stage / ART.name, stage / DATA.name
        art.mkdir()
        data.mkdir()
        dump(art / "source.json", record)
        for name in STREAMS + INPUTS:
            (stage / name).rename((data if name in STREAMS else art) / name)
        # Before an exporter upgrade can renumber materials, remember only the
        # previously declared generated paths. Never infer ownership by glob.
        if (
            BAKED.exists()
            and not BAKED_LIST.exists()
            and (DATA / "scene.json").is_file()
            and (ART / "materials.json").is_file()
        ):
            previous, _ = art_inventory(validate.read_json(DATA / "scene.json"))
            dump(BAKED_LIST, sorted(previous))
        replace_generated(stage, [(art, ART), (data, DATA)])
        print("Prepared", ART, "and", DATA)


def verify():
    record = validate.read_json(ART / "source.json")
    if record.get("survey") != digest(SURVEY) or survey_site(SURVEY) != validate.read_json(
        DATA / "scene.json"
    ).get("site"):
        raise ValueError("Survey changed. Re-run prepare.")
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
    files = [UPROJECT, ART / "source.json", SURVEY]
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
    for tree in ("Needles", "Leaves"):
        if tree in types:
            ids.extend(f"{tree}Shoot_{j}" for j in range(3))
    textures = {
        t.replace("/", "_").replace(".", "_")
        for m in catalog.values()
        for t in m["textures"].values()
    } | {"SurfaceField", "Aerosol"}
    paths = {f"Meshes/SM_{n}.uasset" for n in ids} | {f"Materials/MI_{n}.uasset" for n in catalog}
    paths |= (
        {f"Materials/M_{n}.uasset" for n in types}
        | {
            "Materials/M_GlowAdd.uasset",
            "Materials/M_Beam.uasset",
            "Materials/M_SmokePlume.uasset",
            "Materials/M_Ordnance.uasset",
        }
        | {f"Textures/T_{n}.uasset" for n in textures}
    )
    return paths, f"RESERVOIR_BAKED models={len(ids)} materials={len(catalog)}"


def is_project_app(exe):
    """Only allow an archived app from this project, including after symlink resolution."""
    exe = exe.resolve()
    name = UPROJECT.stem
    if not exe.is_relative_to((SAVED / "Builds").resolve()) or not os.access(exe, os.X_OK):
        return False
    if exe.parts[-4:] != (name + ".app", "Contents", "MacOS", name):
        return False
    try:
        info = plistlib.loads((exe.parents[1] / "Info.plist").read_bytes())
    except (OSError, plistlib.InvalidFileException):
        return False
    return (
        info.get("CFBundleExecutable") == name
        and info.get("CFBundleIdentifier", "").split(".")[-1] == name
    )


def build(engine, env, scene):
    inputs = input_fingerprint()
    folder = SAVED / "Builds" / datetime.now(timezone.utc).astimezone().strftime("%Y%m%d-%H%M%S")
    folder.mkdir(parents=True)
    batches = engine / "Build/BatchFiles"
    project = "-project=" + str(UPROJECT)
    command(
        [
            batches / "Mac/Build.sh",
            UPROJECT.stem + "Editor",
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
        # Retired assets can be replaced by a clean bake of older checkouts.
        known = expected | {
            "Materials/M_Decal.uasset",
            "Materials/M_Glow.uasset",
            "Materials/M_TargetTriplanar.uasset",
            "Materials/M_BlastCloud.uasset",
            "Materials/M_MuzzleStar.uasset",
            "Materials/M_CraterDecal.uasset",
            "Textures/T_BlastVolume.uasset",
            "Textures/T_WaterWaveN.uasset",
            "Textures/T_WaterNoise.uasset",
        }
        if BAKED_LIST.is_file():
            known.update(validate.read_json(BAKED_LIST))
        extra = [
            p
            for p in BAKED.rglob("*")
            if p.is_file() and p.name != ".DS_Store" and str(p.relative_to(BAKED)) not in known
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
                "-NoCrashDialog",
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
                "-AdditionalCookerOptions=-NoSplash -NoSound -unattended -NoCrashDialog",
            ],
            folder / "package.log",
            env,
            timeout=14400,
            audit=folder / "window_check",
        )
        executables = [
            p
            for p in archive.rglob(f"{UPROJECT.stem}.app/Contents/MacOS/{UPROJECT.stem}")
            if is_project_app(p)
        ]
        if len(executables) != 1:
            raise ValueError(f"Cannot find the packaged executable in {archive}")
        exe = executables[0]
        if inputs != input_fingerprint():
            raise ValueError("Project inputs changed during build. Rebuild before launching.")
        dump(BAKED_LIST, sorted(expected))
        state = folder / "built.json"
        dump(state, {"application": str(exe.relative_to(SAVED)), "inputs": inputs})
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
        if is_project_app(exe) and state["inputs"] == input_fingerprint():
            return exe
    return None


def offscreen(exe, dest, mode, audit, width=1600):
    """Run the signed app without a window, then collect its sandboxed exports."""
    dest.mkdir()
    info = plistlib.loads((exe.parents[1] / "Info.plist").read_bytes())
    bundle = info["CFBundleIdentifier"]
    if not re.fullmatch(r"[a-zA-Z0-9-]+(?:[.][a-zA-Z0-9-]+)+", bundle):
        raise ValueError("Invalid application bundle identifier")
    # macOS can purge Data/tmp while the engine is still recording. Keep
    # the session in the app's Library until UE has checked every frame.
    parent = Path.home() / "Library/Containers" / bundle / "Data/Library/ReservoirCaptures"
    temp = parent / ("rw-" + uuid.uuid4().hex)
    verify_shots = mode == "shots"
    marker = "RESERVOIR_COMPLETE"
    if verify_shots:
        options = [f"-RWVerifyShots={temp}", "-Deterministic", "-FPS=60"]
        marker = "RESERVOIR_VERIFY_COMPLETE"
    elif mode == "profile":
        # Use the playable opening with HUD. The app exits on its own and
        # the caller verifies all five GPU captures before accepting the run.
        options = ["-seconds=10"]
        marker = "RESERVOIR_READY"
    else:
        options = [f"-RWBenchmark={mode}", f"-RWStudyDir={temp}"]
        if mode == "film":
            options += ["-Deterministic", "-FPS=30"]
    if mode in ("play", "shots", "profile"):
        commands = (
            "r.SceneCapture.EnableLogging 1,r.Water.SingleLayer.Reflection,"
            "r.Water.SingleLayer.Reflection.Denoising,r.Shadow.Virtual.Enable,"
            "r.Water.SingleLayer.ShadersSupportVSMFiltering,r.Water.SingleLayer.VSMFiltering,"
            "r.RayTracing.Enable,r.Lumen.HardwareRayTracing,r.Lumen.HardwareRayTracing.LightingMode,"
            "r.RayTracing.NumAlwaysResidentLODs,r.ScreenPercentage"
        )
        if verify_shots:
            # Capture the opening and combustion passes in the visual run only.
            # DEFER advances one engine frame. The timing process is uninstrumented.
            commands += ",r.ProfileGPU.ShowUI 0,r.ProfileGPU.ThresholdPercent 0,"
            commands += "DEFER " * 60 + "ProfileGPU,"
            commands += "DEFER " * 206 + "ProfileGPU"
        if mode == "profile":
            commands += ",r.ProfileGPU.ShowUI 0,r.ProfileGPU.ThresholdPercent 0.05"
            for frame in (32, 54, 78, 102, 126):
                commands += "," + "DEFER " * frame + "ProfileGPU"
            commands += "," + "DEFER " * 90 + f"Shot filename={temp}/opening.png nosuffix"
        options.append("-ExecCmds=" + commands)
    try:
        return command(
            [
                exe,
                "-game",
                "-RenderOffscreen",
                "-NoVSync",
                "-NoSplash",
                "-NoSound",
                "-NoCrashDialog",
                "-unattended",
                "-nowrite",
                "-windowed",
                "-ForceRes",
                f"-ResX={width}",
                f"-ResY={width * 9 // 16}",
                "-stdout",
                "-FullStdOutLogOutput",
                f"-abslog={temp}/Game.log",
                *options,
            ],
            dest / "run.log",
            os.environ.copy(),
            marker,
            timeout=1800,
            audit=audit,
        )
    finally:
        if temp.is_dir():
            for path in temp.iterdir():
                if path.suffix == ".png" or path.name == "frames.csv":
                    shutil.move(path, dest / path.name)
            shutil.rmtree(temp)


def link_reviewed_app(exe):
    """Keep a stable Finder entry for the last build that passed review."""
    if not is_project_app(exe):
        raise ValueError("Cannot publish an app outside this project's archives")
    app = exe.parents[2]
    subprocess.run(["/usr/bin/codesign", "--verify", "--deep", "--strict", app], check=True)
    entry = SAVED / app.name
    if entry.is_symlink():
        previous = entry.readlink()
        if ".." in previous.parts or previous.parts[:1] != ("Builds",) or previous.name != app.name:
            raise ValueError(f"Refusing to change unrelated link {entry}")
    elif entry.exists():
        raise ValueError(f"Please move the existing file at {entry} first")
    with tempfile.TemporaryDirectory(dir=SAVED) as tmp:
        link = Path(tmp) / app.name
        link.symlink_to(app.relative_to(SAVED), target_is_directory=True)
        link.replace(entry)
    print(f"Verified {entry} -> {app}")


def encode_film(folder):
    """Encode direct camera captures. Keep the source frames if any check fails."""
    frames = folder / "frames"
    sequence = [frames / f"film_{i:04d}.png" for i in range(600)]
    if sorted(frames.glob("film_*.png")) != sequence:
        raise ValueError("Expected 600 consecutive pictures from the game viewport")
    for first in range(0, 600, 120):
        if digest(sequence[first]) == digest(sequence[first + 119]):
            raise ValueError(f"Frozen recording at {first}")
    output = folder / "ReservoirNatural.mp4"
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-xerror",
            "-nostdin",
            "-framerate",
            "30",
            "-i",
            str(frames / "film_%04d.png"),
            "-an",
            "-c:v",
            "libx264",
            "-threads",
            "4",
            "-crf",
            "16",
            "-pix_fmt",
            "yuv420p",
            "-vf",
            "scale=out_color_matrix=bt709",
            "-colorspace",
            "bt709",
            "-color_primaries",
            "bt709",
            "-color_trc",
            "iec61966-2-1",
            "-movflags",
            "+faststart",
            str(output),
        ],
        check=True,
    )
    probe = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-count_frames",
            "-show_entries",
            "stream=codec_type,width,height,nb_read_frames,r_frame_rate",
            "-of",
            "json",
            str(output),
        ]
    )
    streams = json.loads(probe)["streams"]
    if streams != [
        {
            "codec_type": "video",
            "width": 1600,
            "height": 900,
            "nb_read_frames": "600",
            "r_frame_rate": "30/1",
        }
    ]:
        raise ValueError(f"Unexpected video format: {streams}")
    dump(
        folder / "film.json",
        {
            "build": validate.read_json(SAVED / "built.json"),
            "sha256": digest(output),
            "streams": streams,
        },
    )
    for path in sequence:
        path.unlink()
    print(output)


def run_action(args):
    if args.action == "film":
        if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
            raise ValueError("Video recording requires ffmpeg with libx264 and ffprobe")
        if shutil.disk_usage(PROJECT).free < 4 * 2**30:
            raise ValueError("Free 4 GiB for the raw viewport images first")
    if args.action == "build":
        installation = doctor()
    record = verify()
    scene = validate.read_json(DATA / "scene.json")
    if args.action == "build":
        build(*installation, scene)
        return
    if args.action == "review":
        try:
            import PIL.ImageStat  # noqa: F401
        except ImportError as exc:
            raise ValueError(
                "Install Pillow for pixel measurements with python3 -m pip install Pillow"
            ) from exc
    if args.action in ("play", "compare", "review", "film", "profile"):
        exe = packaged()
        if not exe:
            if args.action in ("play", "film", "profile"):
                raise ValueError("No current packaged application. Run build first.")
            exe = build(*doctor(), scene)
        if args.action == "play":
            subprocess.run(["/usr/bin/open", "-n", str(exe.parents[2])], check=True)
            return
    folder = STUDIES / datetime.now(timezone.utc).astimezone().strftime("%Y%m%d-%H%M%S")
    folder.mkdir(parents=True)
    audit = observer(folder)
    try:
        if args.action == "profile":
            views = {}
            for width in (1600, 1920):
                dest = folder / str(width)
                log = offscreen(exe, dest, "profile", audit, width)
                study.check_play_settings(log)
                (picture,) = dest.glob("opening*.png")
                study.screenshot(picture, width, width * 9 // 16)
                views[str(width)] = {
                    "viewport": [width, width * 9 // 16],
                    "samples": study.graphics_frames(log),
                    "audit": CLEAN.findall(log),
                    "picture": str(picture.relative_to(folder)),
                }
            dump(
                folder / "profile.json",
                {"build": validate.read_json(SAVED / "built.json"), "views": views},
            )
            print("Saved", folder / "profile.json")
            return
        if args.action == "film":
            log = offscreen(exe, folder / "frames", "film", audit)
            if "RESERVOIR_COMPLETE film frames=600" not in log:
                raise ValueError("Camera sequence did not finish")
            encode_film(folder)
            return
        if args.action == "review":
            dump(folder / "inputs.json", validate.read_json(SAVED / "built.json"))
            log = offscreen(exe, folder / "shots", "shots", audit)
            visuals = study.visuals(folder / "shots", log)
            dump(folder / "visuals.json", visuals)
            offscreen(exe, folder / "play", "play", audit)
            frames = study.unreal(folder / "play", scene, "play")
            study.report(folder, {"play": frames}, scale=study.PLAY_SCALE / 100)
            link_reviewed_app(exe)
            return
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
                offscreen(exe, dest, mode, audit)
                measurements[mode] = study.unreal(dest, scene, mode)
            study.report(folder, measurements)
    finally:
        audit.unlink(missing_ok=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "action",
        choices=[
            "doctor",
            "prepare",
            "verify",
            "reference",
            "build",
            "play",
            "compare",
            "review",
            "film",
            "profile",
        ],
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
        print("Reservoir Natural:", exc, file=sys.stderr)
        sys.exit(1)
