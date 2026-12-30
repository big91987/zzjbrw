#!/usr/bin/env python3
"""Build, validate or run the independent Reservoir Fusion vertical slice on Apple Silicon."""

import argparse
import configparser
import hashlib
import io
import json
import os
import plistlib
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager, nullcontext
from datetime import datetime, timezone
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
ROOT = PROJECT.parent
sys.path[:0] = [str(ROOT / "tools"), str(PROJECT / "Tests")]
import check_world as world
import study
import validate

UPROJECT = PROJECT / "ReservoirFusion.uproject"
CODE = PROJECT / "Tools/export_reservoir.gd"
DEFAULT_APP = ROOT / "versions/0.9.13/RedWolf.app"
ART = PROJECT / "SourceArt"
DATA = PROJECT / "Content/ReservoirData"
SAVED = PROJECT / "Saved"
BAKED = PROJECT / "Content/Reservoir"
BAKED_LIST = SAVED / "baked-files.json"
STUDIES = SAVED / "Studies"
VIDEO_SIZE = (3840, 2160)
CHECK_SIZE = (960, 540)
FILM_VIEW_FRAMES = 14 * 30
FILM_FRAMES = len(study.DRIVE_SUN) * FILM_VIEW_FRAMES
FILM_SAMPLES = (60, 180, 330)
ACTION_FRAMES = sum(study.ACTION_LENGTHS)
ACTION_SAMPLES = (
    15,
    74,
    85,
    103,
    155,
    204,
    232,
    283,
    313,
    348,
    389,
    406,
    455,
    469,
    487,
    513,
    565,
    599,
    612,
    674,
    739,
    761,
    818,
    892,
    918,
    972,
    1042,
    1063,
    1081,
    1089,
    1116,
    1149,
    1162,
    1201,
    1256,
    1346,
    *study.BRIDGE_FRAMES["causeway"],
    1459,
    *study.BRIDGE_FRAMES["bridge"],
    1579,
    1598,
    1641,
    1685,
    1708,
    1748,
    1799,
)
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
        json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def observer(folder):
    exe = folder / "window_check"
    subprocess.run(
        ["swiftc", PROJECT / "Tools/window_check.swift", "-o", exe], check=True
    )
    return exe


def godot(args, log, export, audit):
    name = "export" if export else "reference"
    release = None if args.source else world.application_files(args.app)
    target = log.resolve()
    if not world.MAC_EDITOR.is_file():
        raise ValueError(
            f"Godot 4.7.2 missing at {world.MAC_EDITOR}. See tools/macos.py."
        )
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
    if not world.run(
        world.MAC_EDITOR, target, name, flags, "errors=0", 420, audit, release
    ):
        report = SAVED / "export.log" if export else target / "reference.log"
        raise ValueError(f"See {report}")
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
            raise ValueError(
                f"Unexpected files in {dst}. Move them out before importing."
            )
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


def verify_sources():
    record = validate.read_json(ART / "source.json")
    if record["exporter"] != digest(CODE):
        raise ValueError("Exporter changed. Re-run prepare.")
    for name in STREAMS + INPUTS:
        path = (DATA if name in STREAMS else ART) / name
        if record["streams"][name] != digest(path):
            raise ValueError(f"Stream changed. Re-run prepare for {name}")
    for name, expected in record["textures"].items():
        path = validate.ASSETS / name
        if (
            not path.resolve().is_relative_to(validate.ASSETS.resolve())
            or digest(path) != expected
        ):
            raise ValueError("Source texture changed. Re-run prepare for " + name)
    return record


def verify():
    record = verify_sources()
    paths = validate.validate(ART, DATA)
    if set(paths) != set(record["textures"]):
        raise ValueError("Texture inventory changed. Re-run prepare.")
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
            problems.append(
                f"UE {installed} at {folder.parent}, project requires UE {required}"
            )
    if problems:
        raise ValueError("\n".join(problems))
    raise ValueError(
        f"UE {required} not found. Set UE_ROOT to the UE_{required} folder."
    )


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
            errors.append(
                "No suitable full Xcode detected. Epic recommends Xcode 26.1.1."
            )
    else:
        _, _, version, dev = max(supported)
        env["DEVELOPER_DIR"] = str(dev)
        print(version, "   ", dev)
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "test.metal"
            src.write_text(
                "#include <metal_stdlib>\nkernel void check_toolchain() {}\n"
            )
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
                r = subprocess.run(
                    cmd, capture_output=True, text=True, env=env, check=False
                )
                if r.returncode:
                    errors.append(
                        f"Failed {' '.join(cmd[:4])}. Check Xcode first launch and Metal Toolchain. "
                        + (r.stderr or r.stdout).strip()[:320]
                    )
                    break
    print(f"Free disk    {shutil.disk_usage(PROJECT).free / 2**30:.1f} GiB")
    print(
        "Source data ", "prepared" if (ART / "source.json").is_file() else "run prepare"
    )
    if errors:
        raise ValueError("\n".join(errors))
    return engine, env


def command(
    argv,
    log,
    env,
    marker=None,
    timeout=7200,
    audit=None,
    *,
    capture=None,
    play_timing=False,
):
    print(f"{log.stem} …  {log}", flush=True)
    # Measuring with the cooker's low QoS can put the fluid solver on
    # efficiency cores. Keep offscreen rendering separate from scheduling.
    launch = list(argv)
    if not play_timing:
        launch[:0] = [
            "/usr/sbin/taskpolicy",
            "-c",
            "utility",
            "/usr/bin/nice",
            "-n",
            "14",
        ]
    with log.open("wb") as f, capture or nullcontext():
        priority = "inherited" if play_timing else "utility nice=14"
        f.write(f"PROCESS priority={priority}\n".encode())
        f.flush()
        rc = world.execute(launch, f, timeout, audit, PROJECT, env)
        if rc and capture is not None:
            # Tell the consumer which side failed before it sees end of input.
            f.write(f"PROCESS exit={rc}\n".encode())
            raise ValueError(f"{log.stem} failed ({rc}). See {log}")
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
    files = [
        UPROJECT,
        ART / "source.json",
        PROJECT / "Build/Mac/Resources/Info.Template.plist",
    ]
    for subdir in ["Config", "Shaders", "Source"]:
        files += sorted(
            p
            for p in (PROJECT / subdir).rglob("*")
            if p.is_file() and not p.name.startswith(".")
        )
    return {str(p.relative_to(PROJECT)): digest(p) for p in files}


def art_inventory(scene):
    catalog = validate.read_json(ART / "materials.json")
    ids = [model["id"] for model in scene["models"]]
    config = configparser.ConfigParser(strict=False, interpolation=None)
    config.optionxform = str
    config.read(PROJECT / "Config/DefaultGame.ini")
    for name, pitch in config["Reservoir.Fracture"].items():
        if name not in ids or not 5 <= float(pitch) <= 100:
            raise ValueError(f"Invalid fracture spacing {name}={pitch} cm")
    gear = {p["rigid"] for p in scene["hunter"]["parts"] if "rigid" in p}
    ids += [f"Gear_{j:02d}" for j in sorted(gear)]
    ids += ["CannonShell", "AtmMissile", "BrassCase"]
    types = {m["type"] for m in catalog.values()}
    textures = {
        t.replace("/", "_").replace(".", "_")
        for m in catalog.values()
        for t in m["textures"].values()
    } | {"SurfaceField", "Aerosol"}
    paths = {f"Meshes/SM_{n}.uasset" for n in ids} | {
        f"Materials/MI_{n}.uasset" for n in catalog
    }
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
    if not exe.is_relative_to((SAVED / "Builds").resolve()) or not os.access(
        exe, os.X_OK
    ):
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


def verify_mac_app(app):
    subprocess.run(
        ["/usr/bin/codesign", "--verify", "--deep", "--strict", app], check=True
    )


def signed_content(app):
    """Check the UE payload separately from the new executable and its signature."""
    files = plistlib.loads(
        (app / "Contents/_CodeSignature/CodeResources").read_bytes()
    )["files2"]
    ue = {name: value for name, value in files.items() if name.startswith("UE/")}
    if not any(
        name.endswith(".ucas") and value.get("hash2") for name, value in ue.items()
    ):
        raise ValueError(f"Missing signed Mac game payload in {app}")
    return ue


def bake_log(exe):
    """Point tests at the actual native import, even after the old app is retired."""
    folder = exe.parents[5]
    state = validate.read_json(folder / "built.json")
    source = state.get("asset_build", folder.name)
    if not re.fullmatch(r"\d{8}-\d{6}", source):
        raise ValueError("Invalid asset build directory")
    log = folder.parent / source / "bake.log"
    if log.is_file() and log.resolve() == log:
        return log
    # An incremental archive made before the source field was introduced can
    # be traced only while a complete build with identical signed data remains.
    if "asset_build" not in state:
        payload = signed_content(exe.parents[2])
        for candidate in sorted(folder.parent.glob("*/bake.log"), reverse=True):
            app = candidate.parent / "Archive/Mac" / exe.parents[2].name
            if (
                candidate.parent < folder
                and app.is_dir()
                and candidate.resolve() == candidate
                and signed_content(app) == payload
            ):
                return candidate
    raise ValueError(f"Missing import evidence for {folder.name}")


def archive_mac_app(archive, package_log):
    """Keep an independent signed bundle without duplicating unchanged APFS blocks."""
    app = PROJECT / "Binaries/Mac" / (UPROJECT.stem + ".app")
    if "Command CodeSign failed" in package_log or "** BUILD FAILED **" in package_log:
        raise ValueError(
            "Xcode failed to sign or build the Mac application. See package.log"
        )
    if (
        app.is_symlink()
        or f"Finalized {app} for running fully self-contained" not in package_log
    ):
        raise ValueError("No self-contained application from this package run")
    if f"CodeSign {app} " not in package_log:
        raise ValueError("Xcode did not sign the packaged application. See package.log")
    destination = archive / "Mac" / app.name
    destination.parent.mkdir(parents=True)
    # macOS cp -c uses clonefile and falls back to a copy off APFS. Each
    # archive owns its inodes, so future UAT rebuilds cannot change it.
    subprocess.run(["/bin/cp", "-cRp", app, destination], check=True)
    verify_mac_app(destination)


def runtime_only(previous, current):
    """Only the private runtime sources are independent of the asset importer."""
    if previous.keys() != current.keys():
        return False
    changed = [p for p in current if previous[p] != current[p]]
    return bool(changed) and all(
        p.startswith("Source/Reservoir/Private/") and p.endswith((".cpp", ".h"))
        for p in changed
    )


def cook_version(engine, *, legacy=None, editor=False):
    """UBT's generated registrations include the runtime types visible to cooked data."""
    target_name = "UnrealEditor" if editor else "UnrealGame"
    uht = PROJECT / "Intermediate/Build/Mac" / target_name / "Inc/Reservoir/UHT"
    files = sorted(uht.glob("*.gen.cpp"))
    version = engine / "Build/Build.version"
    if not files or not version.is_file():
        return None
    if legacy:
        # Older manifests didn't record UHT. Only migrate an intact local build
        # whose game receipt and registrations predate its signed archive.
        receipt = PROJECT / "Binaries/Mac" / (UPROJECT.stem + ".target")
        if not receipt.is_file() or any(
            path.stat().st_mtime_ns > legacy.stat().st_mtime_ns
            for path in [receipt, *files]
        ):
            return None
        target = validate.read_json(receipt)
        installed = validate.read_json(version)
        if (
            target.get("TargetName") != UPROJECT.stem
            or target.get("Platform") != "Mac"
            or target.get("Configuration") != "Development"
            or target.get("Architecture") != "arm64"
            or not installed.get("Changelist")
            or target.get("Version", {}).get("Changelist") != installed["Changelist"]
        ):
            return None
    return {
        "engine": digest(version),
        "types": {path.name: digest(path) for path in files},
    }


def archived_build(engine=None):
    """Only trust a local build record when the archive has the same manifest."""
    manifest = SAVED / "built.json"
    if not manifest.is_file() or manifest.is_symlink():
        return None
    state = validate.read_json(manifest)
    exe = SAVED / state["application"]
    if exe.resolve() != exe or not is_project_app(exe):
        return None
    archived = exe.parents[5] / "built.json"
    if (
        not archived.is_file()
        or archived.is_symlink()
        or state != validate.read_json(archived)
    ):
        return None
    version = state.get("cook")
    if engine:
        if "cook" not in state:
            version = cook_version(engine, legacy=archived)
        if not version or version["engine"] != digest(engine / "Build/Build.version"):
            return None
    return exe, state["inputs"], version


def packaged(engine=None):
    archive = archived_build(engine)
    if archive:
        exe, previous, _ = archive
        if previous == input_fingerprint():
            return exe
    return None


def reusable_content(engine, inputs):
    """Reuse only a complete, signed Mac stage from a matching project build."""
    archive = archived_build(engine)
    if not archive:
        return None
    exe, previous, version = archive
    if not runtime_only(previous, inputs) or version != cook_version(engine):
        return None
    app = exe.parents[2]
    data = app / "Contents/UE"
    if (
        not (data / "Engine").is_dir()
        or not (data / UPROJECT.stem / "Content/Paks").is_dir()
    ):
        return None
    if data.is_symlink() or any(f.is_symlink() for f in data.rglob("*")):
        return None
    verify_mac_app(app)
    return data, version, bake_log(exe).parent.name


def package_mac(batches, env, folder, reuse=None):
    """Keep UAT's temporary cook and staged Mac bundle out of the final sign."""
    with tempfile.TemporaryDirectory(dir=SAVED, prefix="uat-") as scratch:
        cooked = Path(scratch) / "Cooked" / "Mac"
        stage = Path(scratch) / "Staged"
        common = [
            batches / "RunUAT.sh",
            "BuildCookRun",
            "-project=" + str(UPROJECT),
            "-platform=Mac",
            "-architecture=arm64",
            "-clientconfig=Development",
            "-noP4",
            "-unattended",
            "-skipbuildeditor",
            "-nocompileeditor",
            "-stagingdirectory=" + str(stage),
        ]
        audit = folder / "window_check"
        if reuse is not None:
            # Stage data only. UBT supplies the new executable, UAT and Xcode
            # assemble and sign the bundle using the same path as a full cook.
            stage.mkdir()
            subprocess.run(["/bin/cp", "-cRp", reuse, stage / "Mac"], check=True)
            staged = ""
        else:
            staged = command(
                [
                    *common,
                    "-build",
                    "-cook",
                    "-stage",
                    "-pak",
                    "-skippackage",
                    # ApplePlatform still invokes Xcode for a throwaway app
                    # during staging. Keep the Paks in Stage until packaging.
                    "-xcodebuildoptions=UE_SKIP_STAGEDDATA_SYNC=1",
                    # IoStore normally schedules 2 GiB of compression buffers.
                    # Leave room for the local signer's copy of the executable.
                    f"-AdditionalIoStoreOptions=-MaxCompressionBufferMemory={256 * 2**20}",
                    "-CookOutputDir=" + str(cooked),
                    "-AdditionalCookerOptions=-NoSplash -NoSound -unattended -NoCrashDialog",
                ],
                folder / "stage.log",
                env,
                "STAGE COMMAND COMPLETED",
                timeout=14400,
                audit=audit,
            )
            # UAT can report success even after Xcode runs out of disk space.
            if "No space left on device" in staged:
                raise ValueError(
                    f"No space left while staging the Mac app. See {folder / 'stage.log'}"
                )
            if "Command CodeSign failed" in staged:
                raise ValueError(
                    f"Xcode failed to sign the Mac stage. See {folder / 'stage.log'}"
                )
        data = Path(UPROJECT.stem) / "Content/Paks"
        paks = stage / "Mac" / data
        chunks = list(paks.glob("*.ucas"))
        if (
            "** BUILD FAILED **" in staged
            or not any(p.stem != "global" for p in chunks)
            or not all(p.with_suffix(".utoc").is_file() for p in chunks)
        ):
            raise ValueError("Incomplete Mac stage. See stage.log")
        if reuse is None:
            shutil.rmtree(cooked)
            shutil.rmtree(stage / "Mac" / (UPROJECT.stem + ".app"))
        # UBT signs an executable-only bundle during PostBuildSync. Incremental
        # Xcode can reuse that signature even after syncing in new resources.
        # Leave the standalone executable in place and request a fresh bundle.
        app = PROJECT / "Binaries/Mac" / (UPROJECT.stem + ".app")
        if app.exists():
            info = plistlib.loads((app / "Contents/Info.plist").read_bytes())
            if (
                app.resolve() != app
                or info.get("CFBundleExecutable") != UPROJECT.stem
                or info.get("CFBundleIdentifier") != "local.redwolf.ReservoirFusion"
            ):
                raise ValueError(f"Unexpected Mac build product at {app}")
            app.rename(Path(scratch) / "postbuild.app")
        log = command(
            [
                *common,
                "-skipcook",
                "-skipstage",
                "-skippak",
                "-package",
                "-xcodebuildoptions=UE_SKIP_STAGEDDATA_SYNC=0",
            ],
            folder / "package.log",
            env,
            "PACKAGE COMMAND COMPLETED",
            timeout=14400,
            audit=audit,
        )
        archive = folder / "Archive"
        archive_mac_app(archive, log)
        if reuse is not None and signed_content(reuse.parents[1]) != signed_content(
            archive / "Mac" / app.name
        ):
            raise ValueError("Signed UE data differs from the verified source build")
        packaged_paks = (
            archive / "Mac" / (UPROJECT.stem + ".app") / "Contents/UE" / data
        )
        for path in paks.iterdir():
            if path.is_file() and digest(path) != digest(packaged_paks / path.name):
                raise ValueError(f"Packaged file differs from this stage: {path.name}")
        return archive


def compile_target(engine, env, target, log, audit):
    command(
        [
            engine / "Build/BatchFiles/Mac/Build.sh",
            target,
            "Mac",
            "Development",
            "-project=" + str(UPROJECT),
            "-WaitMutex",
            "-architecture=arm64",
            "-MaxParallelActions=4",
        ],
        log,
        env,
        audit=audit,
    )


def build(engine, env, scene, *, full=False):
    start = time.monotonic()
    inputs = input_fingerprint()
    expected, marker = art_inventory(scene)
    reuse = None if full else reusable_content(engine, inputs)
    folder = (
        SAVED
        / "Builds"
        / datetime.now(timezone.utc).astimezone().strftime("%Y%m%d-%H%M%S")
    )
    folder.mkdir(parents=True)
    batches = engine / "Build/BatchFiles"
    audit = observer(folder)

    if reuse:
        print(
            f"Runtime-only change. Checking game types against {reuse[0]}", flush=True
        )
        compile_target(engine, env, UPROJECT.stem, folder / "game.log", audit)
        if cook_version(engine) != reuse[1]:
            print("Reflected types changed. Running a full cook.", flush=True)
            reuse = None
    backup = folder / "previous"
    if not reuse:
        compile_target(
            engine, env, UPROJECT.stem + "Editor", folder / "compile.log", audit
        )
        if BAKED.is_symlink():
            raise ValueError("The generated asset directory cannot be a link")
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
                if p.is_file()
                and p.name != ".DS_Store"
                and str(p.relative_to(BAKED)) not in known
            ]
            if extra:
                raise ValueError(
                    f"Unexpected files in the bake directory, starting with {extra[0]}."
                )
            BAKED.rename(backup)
    try:
        if not reuse:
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
                audit=audit,
            )
            for asset in sorted(expected):
                if (
                    not (BAKED / asset).is_file()
                    or (BAKED / asset).stat().st_size < 128
                ):
                    raise ValueError("Missing generated asset " + asset)
        else:
            print(
                "Reusing signed UE data. Skipped import, cook and IoStore.", flush=True
            )
        archive = package_mac(batches, env, folder, reuse[0] if reuse else None)
        executables = [
            p
            for p in archive.rglob(
                f"{UPROJECT.stem}.app/Contents/MacOS/{UPROJECT.stem}"
            )
            if is_project_app(p)
        ]
        if len(executables) != 1:
            raise ValueError(f"Cannot find the packaged executable in {archive}")
        exe = executables[0]
        info = plistlib.loads((exe.parents[1] / "Info.plist").read_bytes())
        if info.get("NSHighResolutionCapable") is not True:
            raise ValueError("Packaged application does not allow Retina rendering")
        if inputs != input_fingerprint():
            raise ValueError(
                "Project inputs changed during build. Rebuild before launching."
            )
        if not reuse:
            dump(BAKED_LIST, sorted(expected))
        state = folder / "built.json"
        dump(
            state,
            {
                "application": str(exe.relative_to(SAVED)),
                "asset_build": reuse[2] if reuse else folder.name,
                "inputs": inputs,
                "cook": cook_version(engine),
            },
        )
        shutil.copyfile(state, SAVED / "built.tmp")
        (SAVED / "built.tmp").replace(SAVED / "built.json")
        mode = "incremental" if reuse else "full"
        print(
            f"Packaged {len(expected)} native assets ({mode}, {time.monotonic() - start:.1f}s). Application {exe.parents[2]}"
        )
        return exe
    except BaseException:
        if not reuse:
            if BAKED.is_dir():
                BAKED.rename(folder / "incomplete")
            if backup.exists():
                backup.rename(BAKED)
        raise


def offscreen(exe, dest, mode, audit, width=None, *, stream=False):
    """Run the signed app without a window, then collect its sandboxed exports."""
    dest.mkdir()
    info = plistlib.loads((exe.parents[1] / "Info.plist").read_bytes())
    bundle = info["CFBundleIdentifier"]
    if not re.fullmatch(r"[a-zA-Z0-9-]+(?:[.][a-zA-Z0-9-]+)+", bundle):
        raise ValueError("Invalid application bundle identifier")
    # macOS can purge Data/tmp while the engine is still recording. Keep
    # the session in the app's Library until UE has checked every frame.
    parent = (
        Path.home() / "Library/Containers" / bundle / "Data/Library/ReservoirCaptures"
    )
    temp = parent / ("rw-" + uuid.uuid4().hex)
    verify_shots = mode == "shots"
    recording = mode in ("film", "action")
    if width is None:
        width = VIDEO_SIZE[0] if recording else 1600
    height = width * 9 // 16
    marker = "RESERVOIR_COMPLETE"
    if verify_shots:
        options = [f"-RWVerifyShots={temp}", "-Deterministic", "-FPS=60"]
        marker = "RESERVOIR_VERIFY_COMPLETE"
    elif mode == "profile":
        # Use the playable opening with HUD. The app exits on its own and
        # the caller verifies all five GPU captures before accepting the run.
        options = ["-seconds=300"]
        marker = "RESERVOIR_READY"
    else:
        options = [f"-RWBenchmark={mode}", f"-RWStudyDir={temp}"]
        if recording:
            # AppKit can allocate from Binned3 while its memory tracker is
            # starting up. Only offline Mac captures use the system allocator.
            options += ["-Deterministic", "-FPS=30", "-ansimalloc"]
    if mode in ("play", "shots", "profile", "film", "action"):
        commands = (
            "r.SceneCapture.EnableLogging 1,r.Water.SingleLayer.Reflection,"
            "r.Water.SingleLayer.Reflection.Denoising,r.Shadow.Virtual.Enable,"
            "r.Water.SingleLayer.ShadersSupportVSMFiltering,r.Water.SingleLayer.VSMFiltering,"
            "r.RayTracing.Enable,r.Lumen.HardwareRayTracing,r.Lumen.HardwareRayTracing.LightingMode,"
            "r.RayTracing.NumAlwaysResidentLODs,r.RayTracing.ResidentGeometryMemoryPoolSizeInMB,r.ScreenPercentage,"
            "r.SecondaryScreenPercentage.GameViewport,r.DynamicRes.OperationMode,"
            "r.AntiAliasingMethod,r.TSR.History.ScreenPercentage,r.Lumen.Reflections.DownsampleFactor"
        )
        if verify_shots or mode == "profile" or recording:
            commands += ",r.ProfileGPU.ShowUI 0,r.ProfileGPU.ThresholdPercent 0"
        if verify_shots:
            # Capture the opening and combustion passes in the visual run only.
            # DEFER advances one engine frame. The timing process is uninstrumented.
            commands += (
                ",p.Chaos.Solver.Collision.CullDistance,p.Chaos.Collision.MinCullDistanceScale"
                ",p.Chaos.Solver.Sleep.PartialIslandSleep"
            )
            commands += "," + "DEFER " * 60 + "ProfileGPU,"
            commands += "DEFER " * 206 + "ProfileGPU"
        if recording:
            commands += "," + "DEFER " * 90 + "ProfileGPU"
        if mode == "profile":
            for frame in (32, 54, 78, 102, 126):
                commands += "," + "DEFER " * frame + "ProfileGPU"
            commands += (
                "," + "DEFER " * 90 + f"Shot filename={temp}/opening.png nosuffix"
            )
            # Keep profiling and screenshot stalls out of the measured interval.
            # Disable Finder on completion and keep long frames in the measurement.
            commands += (
                ",t.FPSChart.OpenFolderOnDump 0,t.FPSChart.ExcludeIdleTime 0,"
                "t.FPSChart.MaxFrameDeltaSecsBeforeDiscarding 0"
            )
            commands += "," + "DEFER " * 145 + "StartFPSChart"
            commands += "," + "DEFER " * 265 + "StopFPSChart"
            commands += "," + "DEFER " * 276 + "Quit"
        options.append("-ExecCmds=" + commands)
    timeout = 5400 if recording else 1800
    # The UHD action pass runs ten pre-rolls and reads back 1,800
    # full-resolution images at utility priority.
    if mode == "action" and width == VIDEO_SIZE[0]:
        timeout = 10800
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
                f"-ResY={height}",
                "-stdout",
                "-FullStdOutLogOutput",
                f"-abslog={temp}/Game.log",
                *options,
            ],
            dest / "run.log",
            os.environ.copy(),
            marker,
            timeout=timeout,
            audit=audit,
            play_timing=mode in ("play", "profile"),
            capture=stream_capture(temp, dest.parent, mode) if stream else None,
        )
    finally:
        if temp.is_dir():
            for path in temp.iterdir():
                if path.suffix == ".png" or path.name in (
                    "frames.csv",
                    "drive.csv",
                    "action.csv",
                ):
                    shutil.move(path, dest / path.name)
            shutil.rmtree(temp)


def link_reviewed_app(exe):
    """Keep a stable Finder entry for the last build that passed review."""
    if not is_project_app(exe) or exe != packaged():
        raise ValueError("Cannot publish a stale or unrelated application")
    app = exe.parents[2]
    verify_mac_app(app)
    entry = SAVED / app.name
    if entry.is_symlink():
        previous = entry.readlink()
        if (
            ".." in previous.parts
            or previous.parts[:1] != ("Builds",)
            or previous.name != app.name
        ):
            raise ValueError(f"Refusing to change unrelated link {entry}")
    elif entry.exists():
        raise ValueError(f"Please move the existing file at {entry} first")
    with tempfile.TemporaryDirectory(dir=SAVED) as tmp:
        link = Path(tmp) / app.name
        link.symlink_to(app.relative_to(SAVED), target_is_directory=True)
        link.replace(entry)
    print(f"Verified {entry} -> {app}")


def encode_viewport(frames, output, *, paired, count, packets=None, noon=None):
    """Keep the rear and side takes in the film and pair only matching views."""
    width, height = VIDEO_SIZE
    inputs = []
    if packets is not None:
        inputs = [
            "-f",
            "image2pipe",
            "-framerate",
            "30",
            "-c:v",
            "png",
            "-threads",
            "2",
            "-i",
            "pipe:0",
        ]
        if paired:
            inputs.extend(["-i", str(noon)])
    else:
        for start in (2 * FILM_VIEW_FRAMES, FILM_VIEW_FRAMES) if paired else (0,):
            inputs.extend(
                [
                    "-framerate",
                    "30",
                    "-start_number",
                    str(start),
                    "-start_number_range",
                    "1",
                    "-i",
                    str(frames / "film_%04d.png"),
                ]
            )
    # UE's SDR captures are full-range RGB. Explicitly tag the converted
    # frames: some FFmpeg builds drop codec-only transfer/primary flags.
    matrix = "out_color_matrix=bt709:out_range=tv,format=yuv420p"
    tags = "setsar=1,setparams=range=limited:color_primaries=bt709:color_trc=iec61966-2-1:colorspace=bt709"
    panel = f"scale={width // 2}:{height // 2}:flags=lanczos+accurate_rnd:{matrix}"
    if paired:
        # The streamed right panel is already scaled. Make its transfer to
        # hstack explicit so the decoder cannot cause a second conversion.
        right = (
            "setparams=range=limited:colorspace=bt709" if packets is not None else panel
        )
        filters = [
            "-filter_complex",
            f"[0:v]{panel}[left];[1:v]{right}[right];[left][right]hstack=inputs=2:shortest=1,{tags}",
        ]
    else:
        filters = ["-vf", f"scale={matrix},{tags}"]
    args = [
        "ffmpeg",
        "-v",
        "error",
        "-xerror",
        "-nostdin",
        *inputs,
        *filters,
        "-frames:v",
        str(count),
        "-an",
        "-c:v",
        "libx264",
        "-threads",
        "4",
        "-crf",
        "14",
        "-preset",
        "slow",
        "-refs",
        "4",
        "-movflags",
        "+faststart",
        str(output),
    ]
    if noon is not None and not paired:
        # Losslessly cache the right-hand pixels hstack will consume. QP 0
        # keeps the original YUV planes independent of the lossy main movie.
        args.extend(
            [
                "-map",
                "0:v",
                "-vf",
                f"trim=start_frame={FILM_VIEW_FRAMES},setpts=PTS-STARTPTS,{panel}",
                "-an",
                "-c:v",
                "libx264",
                "-threads",
                "2",
                "-qp",
                "0",
                str(noon),
            ]
        )
    if packets is None:
        subprocess.run(args, check=True)
        return
    with subprocess.Popen(args, stdin=subprocess.PIPE) as encoder:
        try:
            for packet in packets:
                encoder.stdin.write(packet)
            encoder.stdin.close()
            if encoder.wait(timeout=300):
                raise subprocess.CalledProcessError(encoder.returncode, args)
        except BaseException:
            encoder.kill()
            raise


def video_streams(output, count, *, paired=False):
    width, height = VIDEO_SIZE
    if paired:
        height //= 2
    probe = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-count_frames",
            "-show_entries",
            (
                "stream=codec_type,width,height,nb_read_frames,r_frame_rate,"
                "sample_aspect_ratio,color_space,color_primaries,color_transfer,color_range"
            ),
            "-of",
            "json",
            str(output),
        ]
    )
    streams = json.loads(probe)["streams"]
    if streams != [
        {
            "codec_type": "video",
            "width": width,
            "height": height,
            "nb_read_frames": str(count),
            "r_frame_rate": "30/1",
            "sample_aspect_ratio": "1:1",
            "color_space": "bt709",
            "color_primaries": "bt709",
            "color_transfer": "iec61966-2-1",
            "color_range": "tv",
        }
    ]:
        raise ValueError(f"Unexpected video format: {streams}")
    return streams


def check_video_frame(movie, frame, sources):
    """Compare the decoded luma of each view to its own raw game frame."""
    from PIL import Image, ImageChops, ImageStat

    raw = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-xerror",
            "-nostdin",
            "-ss",
            str(frame / 30),
            "-i",
            movie,
            "-frames:v",
            "1",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "gray",
            "-",
        ]
    )
    width, height = VIDEO_SIZE
    panel = (width // len(sources), height // len(sources))
    decoded = Image.frombytes("L", (width, panel[1]), raw)
    for i, source in enumerate(sources):
        with Image.open(source) as image:
            if image.size != VIDEO_SIZE:
                raise ValueError(f"Incorrect source size {image.size} in {source}")
            expected = image.convert("RGB").convert("L", (0.2126, 0.7152, 0.0722, 0))
            if expected.size != panel:
                expected = expected.resize(panel, Image.Resampling.LANCZOS)
        measured = decoded.crop((panel[0] * i, 0, panel[0] * (i + 1), panel[1]))
        error = ImageStat.Stat(ImageChops.difference(measured, expected)).mean[0]
        if error > 6:
            raise ValueError(
                f"{movie.name} frame {frame}, view {i} differs from {source.name} by {error:.2f}"
            )


def viewport_sequence(frames, count, size=VIDEO_SIZE, *, retained=None):
    from PIL import Image

    sequence = [frames / f"film_{i:04d}.png" for i in range(count)]
    expected = sequence if retained is None else [sequence[i] for i in sorted(retained)]
    if sorted(frames.glob("film_*.png")) != expected:
        raise ValueError(
            f"Expected {count} consecutive pictures from the game viewport"
        )
    previous = None
    for index, path in enumerate(sequence):
        if retained is not None and index not in retained:
            continue
        with Image.open(path) as picture:
            if picture.format != "PNG" or picture.size != size:
                raise ValueError(
                    f"Expected {size[0]}x{size[1]} viewport PNG at frame {index}, got {picture.size}"
                )
        current = digest(path)
        if previous == current:
            raise ValueError(f"Frozen game viewport at {index}")
        previous = current
    return sequence


def read_capture(path, stopped):
    """Never consume a PNG before the viewport has finished writing it."""
    while True:
        finished = stopped.is_set()
        if path.exists() and path.stat().st_size >= 12:
            with path.open("rb") as f:
                f.seek(-12, 2)
                if f.read() == b"\0\0\0\0IEND\xaeB\x60\x82":
                    f.seek(0)
                    return f.read()
        if finished:
            raise ValueError(f"Missing or truncated viewport frame {path.name}")
        # Bound the wait even when a damaged frame has been skipped by the
        # producer. Never let later pictures accumulate until the disk fills.
        if path.with_name(f"film_{int(path.stem[5:]) + 8:04d}.png").exists():
            raise ValueError(f"Missing or truncated viewport frame {path.name}")
        stopped.wait(0.1)


def stream_frames(frames, mode, stopped):
    """Feed the original PNGs to the encoder once. Retain the comparison samples."""
    from PIL import Image

    action = mode == "action"
    total = ACTION_FRAMES if action else FILM_FRAMES
    previous = None
    for i in range(total):
        # The game checks the last image on disk before declaring success.
        if i == total - 1:
            stopped.wait()
        if i % 15 == 0 and shutil.disk_usage(PROJECT).free < 2 * 2**30:
            raise ValueError("Less than 2 GiB left during viewport capture")
        path = frames / f"film_{i:04d}.png"
        png = read_capture(path, stopped)
        with Image.open(io.BytesIO(png)) as picture:
            if picture.format != "PNG" or picture.size != VIDEO_SIZE:
                raise ValueError(f"Incorrect viewport size at {path.name}")
            picture.verify()
        current = hashlib.sha256(png).digest()
        if current == previous:
            raise ValueError(f"Frozen game viewport at {i}")
        previous = current
        yield png
        keep = i in ACTION_SAMPLES if action else i % FILM_VIEW_FRAMES in FILM_SAMPLES
        if not keep:
            path.unlink()


@contextmanager
def stream_capture(frames, folder, mode):
    """Keep only sampled originals and a temporary lossless comparison panel."""
    stopped = threading.Event()
    failure = folder / "capture.failed"

    def consume():
        from itertools import islice

        try:
            packets = stream_frames(frames, mode, stopped)
            if mode == "action":
                encode_viewport(
                    frames,
                    folder / "action.partial.mp4",
                    paired=False,
                    count=ACTION_FRAMES,
                    packets=packets,
                )
            else:
                with tempfile.TemporaryDirectory(dir=folder) as tmp:
                    count = 2 * FILM_VIEW_FRAMES
                    noon = Path(tmp) / "noon.mp4"
                    encode_viewport(
                        frames,
                        folder / "drive.partial.mp4",
                        paired=False,
                        count=count,
                        packets=islice(packets, count),
                        noon=noon,
                    )
                    encode_viewport(
                        frames,
                        folder / "sync.partial.mp4",
                        paired=True,
                        count=FILM_VIEW_FRAMES,
                        packets=packets,
                        noon=noon,
                    )
        except Exception as exc:
            failure.write_text(str(exc))
            raise

    with ThreadPoolExecutor(1) as pool:
        task = pool.submit(consume)
        try:
            yield
        finally:
            # A failed producer leaves a short stream. Check the encoder's
            # status before stopping it, so that EOF cannot mask the exit code.
            check_encoder = sys.exc_info()[0] is None or failure.exists()
            stopped.set()
            if check_encoder:
                task.result()


def encode_action(folder, check_only=False, *, stream=False):
    frames = folder / "frames"
    sequence = viewport_sequence(
        frames,
        ACTION_FRAMES,
        CHECK_SIZE if check_only else VIDEO_SIZE,
        retained=ACTION_SAMPLES if stream else None,
    )
    measurements = study.action_takes(frames)
    if check_only:
        # Diagnostic captures never qualify as a full-resolution recording.
        dump(folder / "action-check.json", measurements)
        print(measurements)
        print(folder / "action-check.json")
        return
    output = folder / "ReservoirFusion-Destruction.mp4"
    partial = folder / "action.partial.mp4"
    if not stream:
        encode_viewport(frames, partial, paired=False, count=ACTION_FRAMES)
    streams = video_streams(partial, ACTION_FRAMES)
    for index in ACTION_SAMPLES:
        check_video_frame(partial, index, [sequence[index]])
    partial.rename(output)
    dump(
        folder / "action.json",
        {
            "build": validate.read_json(folder / "inputs.json"),
            "sha256": digest(output),
            "measurements": measurements,
            "streams": streams,
        },
    )
    if not stream:
        for index, path in enumerate(sequence):
            if index not in ACTION_SAMPLES:
                path.unlink()
    print(measurements)
    print(output)


def encode_film(folder, *, stream=False):
    """Publish only after the cameras, tracks and sampled frames agree."""
    frames = folder / "frames"
    kept = [i for i in range(FILM_FRAMES) if i % FILM_VIEW_FRAMES in FILM_SAMPLES]
    sequence = viewport_sequence(frames, FILM_FRAMES, retained=kept if stream else None)
    takes = study.driving_takes(frames, FILM_VIEW_FRAMES)
    output = folder / "ReservoirFusion-Drive.mp4"
    paired = folder / "ReservoirFusion-Sync.mp4"
    main = folder / "drive.partial.mp4"
    sync = folder / "sync.partial.mp4"
    if not stream:
        encode_viewport(frames, main, paired=False, count=2 * FILM_VIEW_FRAMES)
        encode_viewport(frames, sync, paired=True, count=FILM_VIEW_FRAMES)
    streams = video_streams(main, 2 * FILM_VIEW_FRAMES)
    comparison = video_streams(sync, FILM_VIEW_FRAMES, paired=True)
    for frame in FILM_SAMPLES:
        rear, noon, sunset = sequence[frame::FILM_VIEW_FRAMES]
        check_video_frame(main, frame, [rear])
        check_video_frame(main, frame + FILM_VIEW_FRAMES, [noon])
        check_video_frame(sync, frame, [sunset, noon])
    main.rename(output)
    sync.rename(paired)
    dump(
        folder / "film.json",
        {
            "build": validate.read_json(folder / "inputs.json"),
            "sha256": digest(output),
            "takes": takes,
            "paired": {"sha256": digest(paired), "streams": comparison},
            "streams": streams,
        },
    )
    # Keep representative full-resolution frames for close inspection.
    if not stream:
        for index, path in enumerate(sequence):
            if index not in kept:
                path.unlink()
    print(output)
    print(paired)


def preview(check_only):
    """Run the real game against the editor's native assets, without packaging."""
    started = time.monotonic()
    engine, env = doctor()
    verify_sources()
    inputs = input_fingerprint()
    manifest = SAVED / "built.json"
    state = (
        validate.read_json(manifest)
        if manifest.is_file() and not manifest.is_symlink()
        else {}
    )
    previous = state.get("inputs", {})
    version = state.get("cook")
    if previous and "cook" not in state:
        archive = archived_build(engine)
        version = archive[2] if archive else None
    expected, _ = art_inventory(validate.read_json(DATA / "scene.json"))
    if (
        (previous != inputs and not runtime_only(previous, inputs))
        or not version
        or version["engine"] != digest(engine / "Build/Build.version")
        or not BAKED_LIST.is_file()
        or BAKED_LIST.is_symlink()
        or set(validate.read_json(BAKED_LIST)) != expected
        or BAKED.resolve() != BAKED
        or any(
            not (BAKED / f).is_file() or (BAKED / f).stat().st_size < 128
            for f in expected
        )
    ):
        raise ValueError(
            "Native assets missing or changed. Run build --full before preview."
        )
    folder = SAVED / "Preview"
    folder.mkdir(parents=True, exist_ok=True)
    audit = observer(folder)
    compile_target(engine, env, UPROJECT.stem + "Editor", folder / "compile.log", audit)
    if cook_version(engine, editor=True) != version:
        raise ValueError("Native types changed. Run build --full before preview.")
    if inputs != input_fingerprint():
        raise ValueError("Project changed during preview build. Re-run preview.")
    print(
        f"Editor game ready in {time.monotonic() - started:.1f}s. No cook or packaging.",
        flush=True,
    )
    flags = [str(UPROJECT), "-game", "-NoSplash", "-NoP4", "-windowed"]
    if not check_only:
        subprocess.run(
            [
                "/usr/bin/open",
                "-n",
                engine / "Binaries/Mac/UnrealEditor.app",
                "--args",
                *flags,
            ],
            env=env,
            check=True,
        )
        return
    with tempfile.TemporaryDirectory(dir=folder) as temp:
        log = command(
            [
                engine / "Binaries/Mac/UnrealEditor-Cmd",
                *flags,
                "-RenderOffscreen",
                "-unattended",
                "-NoCrashDialog",
                "-NoSound",
                "-NoVSync",
                "-nowrite",
                "-ForceRes",
                "-ResX=1600",
                "-ResY=900",
                "-stdout",
                "-FullStdOutLogOutput",
                f"-abslog={temp}/Game.log",
                f"-RWVerifyShots={temp}",
                "-Deterministic",
                "-FPS=60",
                "-ExecCmds=" + "DEFER " * 105 + "Quit",
            ],
            folder / "run.log",
            env,
            "RESERVOIR_READY",
            timeout=700,
            audit=audit,
            play_timing=True,
        )
        study.check_pointer(log)
        study.screenshot(Path(temp) / "opening.png")
    print(f"Preview and controls checked in {time.monotonic() - started:.1f}s")


def run_action(args):
    if args.action == "preview":
        preview(args.check_only)
        return
    installation = doctor() if args.action in ("build", "review") else None
    exe = None
    if not args.full and args.action != "reference":
        exe = packaged(installation[0] if installation else None)
    if args.action in ("play", "build") and exe:
        verify_sources()
        verify_mac_app(exe.parents[2])
        if args.action == "play":
            subprocess.run(["/usr/bin/open", "-n", str(exe.parents[2])], check=True)
        else:
            print("Already packaged", exe.parents[2])
        return
    if args.action == "play":
        raise ValueError("No current application. Use preview or run build first.")
    if args.check_only:
        if shutil.disk_usage(PROJECT).free < 3 * 2**30:
            raise ValueError("Free 3 GiB for the action check first")
    elif args.action in ("film", "action"):
        if (
            not shutil.which("ffmpeg")
            or not shutil.which("ffprobe")
            or " libx264 "
            not in subprocess.check_output(
                ["ffmpeg", "-hide_banner", "-encoders"], text=True
            )
        ):
            raise ValueError("Video recording requires ffmpeg with libx264 and ffprobe")
        # UHD PNGs average 16 MiB in this scene. Allow room for the streams and encoder.
        required_gib = 24 if args.action == "film" else 35
        if args.stream:
            # At 1080p the lossless panel used ~0.64 GiB on sampled footage.
            # Allow 2.5 GiB for it, both movies and the native samples, in
            # addition to the 2 GiB free-space floor checked during capture.
            required_gib = 4.5 if args.action == "film" else 6
        if shutil.disk_usage(PROJECT).free < required_gib * 2**30:
            raise ValueError(f"Free {required_gib} GiB for the UHD recording first")
    record = verify()
    scene = validate.read_json(DATA / "scene.json")
    if args.action == "build":
        build(*installation, scene, full=args.full)
        return
    if args.action in ("review", "film", "action"):
        try:
            import PIL.ImageStat  # noqa: F401

            if args.action == "film":
                from PIL.Image import Resampling  # noqa: F401
        except ImportError as exc:
            raise ValueError(
                "Install the image checks with python3 -m pip install 'Pillow>=9.1'"
            ) from exc
    if args.action in ("compare", "review", "film", "action", "profile") and not exe:
        if args.action in ("film", "action", "profile"):
            raise ValueError("No current packaged application. Run build first.")
        exe = build(*(installation or doctor()), scene, full=args.full)
    folder = STUDIES / datetime.now(timezone.utc).astimezone().strftime("%Y%m%d-%H%M%S")
    folder.mkdir(parents=True)
    audit = observer(folder)
    try:
        if args.action == "profile":
            views = {}
            for width in (1600, 1920, 2560, VIDEO_SIZE[0]):
                dest = folder / str(width)
                log = offscreen(exe, dest, "profile", audit, width)
                study.check_play_settings(log)
                study.check_native_view(log, width, width * 9 // 16)
                (picture,) = dest.glob("opening*.png")
                study.screenshot(picture, width, width * 9 // 16)
                views[str(width)] = {
                    "viewport": [width, width * 9 // 16],
                    "samples": study.graphics_frames(log),
                    "play": study.opening_speed(log),
                    "audit": CLEAN.findall(log),
                    "picture": str(picture.relative_to(folder)),
                }
            dump(
                folder / "profile.json",
                {"build": validate.read_json(SAVED / "built.json"), "views": views},
            )
            print("Saved", folder / "profile.json")
            return
        if args.action in ("film", "action"):
            dump(folder / "inputs.json", validate.read_json(SAVED / "built.json"))
            size = CHECK_SIZE if args.check_only else VIDEO_SIZE
            log = offscreen(
                exe, folder / "frames", args.action, audit, size[0], stream=args.stream
            )
            study.check_play_settings(log)
            study.check_native_view(log, *size)
            count = FILM_FRAMES if args.action == "film" else ACTION_FRAMES
            if f"RESERVOIR_COMPLETE {args.action} frames={count}" not in log:
                raise ValueError("Driving sequence did not finish")
            if args.action == "film":
                encode_film(folder, stream=args.stream)
            else:
                encode_action(folder, args.check_only, stream=args.stream)
            return
        if args.action == "review":
            dump(folder / "inputs.json", validate.read_json(SAVED / "built.json"))
            log = offscreen(exe, folder / "shots", "shots", audit)
            visuals = study.visuals(folder / "shots", log)
            dump(folder / "visuals.json", visuals)
            offscreen(exe, folder / "play", "play", audit)
            frames = study.unreal(folder / "play", scene, "play")
            study.report(folder, {"play": frames})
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


def retired_build_outputs(*, verify_kept=False):
    """Keep the published build, one playable predecessor and all newer work."""
    base = SAVED / "Builds"
    name = UPROJECT.stem
    entry = SAVED / (name + ".app")
    if base.resolve() != base or not entry.is_symlink():
        raise ValueError("No local reviewed build to keep")
    exe = Path("Archive/Mac") / entry.name / "Contents/MacOS" / name
    active = entry.resolve()
    state = validate.read_json(SAVED / "built.json")
    current = SAVED / state["application"]
    stamp = r"\d{8}-\d{6}"
    if (
        not active.is_relative_to(base)
        or len(active.relative_to(base).parts) != 4
        or not re.fullmatch(stamp, active.parents[2].name)
        or current != active.parents[2] / exe
        or active != current.parents[2]
        or current.resolve() != current
        or not is_project_app(current)
        or state != validate.read_json(active.parents[2] / "built.json")
    ):
        raise ValueError("Published and built applications must agree before cleanup")
    if verify_kept:
        verify_mac_app(active)
    assets = (
        {Path(p) for p in validate.read_json(BAKED_LIST) if p.endswith(".uasset")}
        if BAKED_LIST.is_file() and not BAKED_LIST.is_symlink()
        else set()
    )
    asset_dirs = {p.parent for p in assets}
    installed = (
        bool(assets)
        and BAKED.resolve() == BAKED
        and all(
            (BAKED / p).is_file() and (BAKED / p).resolve() == BAKED / p for p in assets
        )
    )

    def generated_only(directory):
        return (
            bool(assets)
            and directory.is_dir()
            and not directory.is_symlink()
            and all(
                not p.is_symlink()
                and (
                    (p.is_dir() and p.relative_to(directory) in asset_dirs)
                    or (p.is_file() and p.relative_to(directory) in assets)
                )
                for p in directory.rglob("*")
            )
        )

    rollback = None
    for folder in sorted(base.iterdir(), reverse=True):
        state = folder / "built.json"
        if (
            not re.fullmatch(stamp, folder.name)
            or folder > active.parents[2]
            or folder.is_symlink()
            or state.is_symlink()
        ):
            continue
        if not state.is_file():
            # A failed import is disposable only after the previous assets
            # were restored and a later build passed review.
            log = folder / "bake.log"
            if (
                installed
                and not (folder / "previous").exists()
                and log.is_file()
                and not log.is_symlink()
                and "-run=ReservoirBake " in log.read_text(errors="replace")
                and generated_only(folder / "incomplete")
            ):
                yield folder / "incomplete"
            continue
        binary = folder / exe
        if (
            SAVED / validate.read_json(state)["application"] != binary
            or binary.resolve() != binary
        ):
            continue
        app = binary.parents[2]
        if app.exists() and not is_project_app(binary):
            continue
        if app != active and app.exists():
            if rollback is None:
                if verify_kept:
                    verify_mac_app(app)
                rollback = app
            elif not any(p.is_symlink() for p in app.rglob("*")):
                yield app
        previous = folder / "previous"
        if (installed or app not in (active, rollback)) and generated_only(previous):
            yield previous


def busy_output(path):
    result = subprocess.run(
        ["/usr/sbin/lsof", "-n", "-P", "-t", "+D", path],
        capture_output=True,
        check=False,
    )
    return result.returncode != 1 or bool(result.stderr or result.stdout)


def retired_samples():
    """Only generated PNG samples from retired builds with intact final movies."""
    active = (SAVED / (UPROJECT.stem + ".app")).resolve().parents[2]
    if not STUDIES.is_dir() or STUDIES.resolve() != STUDIES:
        return
    for folder in sorted(STUDIES.iterdir()):
        frames = folder / "frames"
        if (
            not re.fullmatch(r"\d{8}-\d{6}", folder.name)
            or not frames.is_dir()
            or frames.resolve() != frames
        ):
            continue
        for kind, title in (("action", "Destruction"), ("film", "Drive")):
            report = folder / (kind + ".json")
            movie = folder / f"ReservoirFusion-{title}.mp4"
            if (
                not report.is_file()
                or report.is_symlink()
                or not movie.is_file()
                or movie.is_symlink()
            ):
                continue
            indices = (
                ACTION_SAMPLES
                if kind == "action"
                else (
                    i
                    for i in range(FILM_FRAMES)
                    if i % FILM_VIEW_FRAMES in FILM_SAMPLES
                )
            )
            samples = []
            for index in indices:
                file = frames / f"film_{index:04d}.png"
                if (
                    file.is_file()
                    and not file.is_symlink()
                    and file.stat().st_mtime_ns <= report.stat().st_mtime_ns
                ):
                    samples.append(file)
            if not samples:
                continue
            record = validate.read_json(report)
            state = record.get("build", {})
            parts = Path(state.get("application", "")).parts
            if len(parts) < 2 or not re.fullmatch(r"\d{8}-\d{6}", parts[1]):
                continue
            root = SAVED / "Builds" / parts[1]
            app = root / "Archive/Mac" / (UPROJECT.stem + ".app")
            manifest = root / "built.json"
            if (
                root < active
                and root.resolve() == root
                and not app.exists()
                and not app.is_symlink()
                and manifest.is_file()
                and not manifest.is_symlink()
                and state == validate.read_json(manifest)
                and SAVED / state["application"]
                == app / "Contents/MacOS" / UPROJECT.stem
                and digest(movie) == record.get("sha256")
            ):
                yield frames, samples
                break


def clean_builds(apply, *, samples=False):
    """Preserve movies, manifests, logs, and directories with open files."""
    before = shutil.disk_usage(SAVED).free
    candidates = list(retired_build_outputs(verify_kept=apply))
    captures = list(retired_samples()) if samples else []
    if not candidates and not captures:
        print("No retired build outputs eligible for cleanup.")
        return
    for path in candidates:
        if not apply:
            size = sum(p.stat().st_size for p in path.rglob("*") if p.is_file())
            print(f"Candidate {size / 2**30:.2f} GiB", path)
            continue
        if path.suffix == ".app":
            verify_mac_app(path)
        if busy_output(path):
            print("Kept busy or inaccessible output", path)
            continue
        if path.resolve() != path or path not in retired_build_outputs():
            raise ValueError(f"Build path changed during cleanup: {path}")
        shutil.rmtree(path)
        print("Removed", path, flush=True)
    for directory, files in captures:
        if not apply:
            size = sum(f.stat().st_size for f in files)
            print(f"Candidate {size / 2**30:.2f} GiB ({len(files)} samples)", directory)
        elif directory.resolve() == directory and not busy_output(directory):
            for path in files:
                if path.resolve() == path and path.is_file():
                    path.unlink()
            print("Removed old validation samples", directory, flush=True)
    if apply:
        delta = shutil.disk_usage(SAVED).free - before
        print(f"Free space change {delta / 2**30:+.2f} GiB")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "action",
        choices=[
            "doctor",
            "clean",
            "prepare",
            "verify",
            "reference",
            "build",
            "preview",
            "play",
            "compare",
            "review",
            "film",
            "action",
            "profile",
        ],
    )
    src = p.add_mutually_exclusive_group()
    src.add_argument(
        "--app",
        type=Path,
        default=DEFAULT_APP,
        help="signed RedWolf.app, default 0.9.13",
    )
    src.add_argument(
        "--source",
        action="store_true",
        help="use pre-imported Godot development sources",
    )
    p.add_argument(
        "--apply",
        action="store_true",
        help="clean only: delete the listed retired outputs instead of previewing",
    )
    p.add_argument(
        "--samples",
        action="store_true",
        help="clean only: include retired PNG samples with a verified final movie",
    )
    p.add_argument(
        "--check-only",
        action="store_true",
        help="test preview controls offscreen, or check action physics at 960x540 without a movie",
    )
    p.add_argument(
        "--stream",
        action="store_true",
        help="encode full-size action or film PNGs during capture and keep only validation samples",
    )
    p.add_argument(
        "--full",
        action="store_true",
        help="build or review: force a fresh asset import, cook and package",
    )
    args = p.parse_args()
    if args.full and args.action not in ("build", "review"):
        p.error("--full requires build or review")
    if (args.apply or args.samples) and args.action != "clean":
        p.error("--apply and --samples require clean")
    if args.stream and (args.check_only or args.action not in ("action", "film")):
        p.error("--stream requires full-resolution action or film")
    if args.check_only and args.action not in ("action", "preview"):
        p.error("--check-only requires action or preview")
    if args.action == "clean":
        clean_builds(args.apply, samples=args.samples)
    elif args.action == "prepare":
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
        print("Reservoir Fusion:", exc, file=sys.stderr)
        sys.exit(1)
