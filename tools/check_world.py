#!/usr/bin/env python3
"""World import, offscreen stills, and explicitly selected playable checks.

All routes load the shared game. The default command only imports and checks
the project. Use --photos for viewing environments without input, --run or
--full for live interaction tests. The runner never starts a desktop window.
"""

import argparse
import os
import platform
import plistlib
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from macos import EXE as MAC_EDITOR, METAL_LOADING_KEY

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "godot"
ISSUE = re.compile(r"^(?:ERROR:|SCRIPT ERROR:|WARNING:|FAIL\b|FATAL:)", re.MULTILINE)
PNG = b"\x89PNG\r\n\x1a\n"


def scenarios(file):
    code = (PROJECT / "tests" / file).read_text(encoding="utf-8")
    return sorted(set(re.findall(r'has\("--([a-z]+)"\)', code)) - {"photos"})


def photo_sets():
    code = (PROJECT / "tests/survey.gd").read_text(encoding="utf-8")
    cameras = re.search(r"var\s+cameras\s*:?=\s*\{([^}]+)\}", code)
    if not cameras:
        raise ValueError("No camera list in survey.gd")
    return sorted(re.findall(r'"([a-z0-9_]+)"\s*:', cameras[1]))


PHOTOS = photo_sets()
DRIVES = scenarios("play_check.gd")
SURVEYS = scenarios("survey.gd")
ROUTES = ["startup-check", "close-materials", "drive-check", *DRIVES, "survey", *SURVEYS]


def camera_flags():
    # On macOS the regular display driver activates the app even for
    # no-focus windows. The embedded engine uses a standalone Metal layer.
    # The local debugger is required to receive that driver's messages.
    if sys.platform != "darwin" or platform.machine() != "arm64":
        raise SystemExit(
            "Offscreen rendering requires the Godot 4.7 Apple Silicon editor. No window opened."
        )
    return [
        "--embedded",
        "--debug",
        "--ignore-error-breaks",
        "--rendering-driver",
        "metal",
        "--audio-driver",
        "Dummy",
    ]


def stills(log, folder):
    images = []
    for name in re.findall(r"^SAVED_SHOT: (.+)$", log, re.MULTILINE):
        file = folder / name
        with file.open("rb") as f:
            header = f.read(24)
        if (
            len(header) != 24
            or header[:8] != PNG
            or header[12:16] != b"IHDR"
            or min(struct.unpack(">II", header[16:])) < 360
        ):
            raise ValueError(f"Invalid screenshot {file.name}")
        images.append(file)
    return images


def execute(command, stream, timeout, observer, cwd=None, env=None):
    with subprocess.Popen(
        command,
        cwd=cwd,
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=stream,
        stderr=subprocess.STDOUT,
    ) as game:
        audit = None
        try:
            if observer is None:
                return game.wait(timeout)
            audit = subprocess.Popen(
                [observer, str(game.pid)],
                stdin=subprocess.DEVNULL,
                stdout=stream,
                stderr=subprocess.STDOUT,
            )
            deadline = time.monotonic() + timeout
            while game.poll() is None:
                if audit.poll() is not None and game.poll() is None:
                    raise ValueError(
                        "Background check ended while the game was still running"
                    )
                if time.monotonic() >= deadline:
                    raise subprocess.TimeoutExpired(command, timeout)
                try:
                    game.wait(0.25)
                except subprocess.TimeoutExpired:
                    continue
            if audit.wait(5):
                raise ValueError("Could not verify background rendering")
            return game.returncode
        finally:
            for child in (game, audit):
                if child is not None and child.poll() is None:
                    child.kill()
                    child.wait()


def run(godot, folder, name, flags, marker, timeout, observer=None, application=None):
    log = folder / (name + ".log")
    start = time.monotonic()
    env = None
    if application:
        binary, pack, metal_loading = application
        # Launch Services applies the bundle setting when opened from Finder.
        # A direct child process only inherits the terminal's environment.
        env = os.environ.copy()
        if metal_loading:
            env[METAL_LOADING_KEY] = metal_loading
        else:
            env.pop(METAL_LOADING_KEY, None)
        # The Mac release template runs headless game routes, but ignores
        # --script. Use the editor with the signed pack for custom entry
        # points as well as embedded Metal frames.
        command = (
            [binary, *flags]
            if "--headless" in flags and "--script" not in flags
            else [godot, "--main-pack", str(pack), *flags]
        )
    else:
        command = [godot, "--path", str(PROJECT), *flags]
    if sys.platform == "darwin":
        command = [
            "/usr/sbin/taskpolicy",
            "-c",
            "utility",
            "/usr/bin/nice",
            "-n",
            "14",
            *command,
        ]
    print(f"{name} …", flush=True)
    if not application and "--embedded" not in flags:
        observer = None
    proof = None
    try:
        with log.open("wb") as stream:
            result = execute(
                command, stream, timeout, observer, folder if application else None, env
            )
        output = log.read_text(encoding="utf-8", errors="replace")
        proof = re.search(
            r"^BACKGROUND samples=([1-9]\d*) visible=0 frontmost=0$",
            output,
            re.MULTILINE,
        )
        if observer and not proof:
            raise SystemExit(
                f"Stopped after {name}: missing visibility report, see {log}"
            )
        if result or ISSUE.search(output) or marker not in output:
            # Repeated driver messages must not crowd the actual failed
            # assertion out of the summary. Keep every occurrence in the log.
            errors = dict.fromkeys(
                line for line in output.splitlines() if ISSUE.match(line)
            )
            report = sorted(errors, key=lambda line: line.startswith("WARNING:"))
            for line in (report or output.splitlines()[-3:])[:8]:
                print(line[:200], file=sys.stderr)
            raise ValueError(f"exit {result}, expected {marker or 'clean log'}")
        images = stills(output, folder)
        if len(images) != len(set(images)):
            raise ValueError("Two captures overwrote the same file")
        if any(f.startswith("--shot-dir=") for f in flags) and any(
            image.parent != folder / "shots" / name for image in images
        ):
            raise ValueError("Capture outside its route directory")
        if name == "photos" and not images:
            raise ValueError("No screenshots")
        if name == "turnaround":
            views = ["front", "left", "back", "right", "turnaround"]
            captured = [p.stem for p in images]
            # An older signed pack runs its own version of turnaround.gd.
            portraits = ["bust", "expressions", "lighting"]
            legacy = application and captured in (
                [*views, "expressions"], [*views, *portraits[:2]], [*views, *portraits]
            )
            if not legacy and captured != [*views, "head", *portraits]:
                raise ValueError("Missing a model view, head, expression sheet or lighting check")
        if name == "startup-check" and [p.name for p in images] != [
            "on_route.png",
            "first_drive.png",
        ]:
            raise ValueError("Expected the loading screen and the first driving view")
    except (subprocess.TimeoutExpired, OSError, ValueError) as err:
        # A missing observer or a focus violation must stop the batch.
        # Ordinary game failures with a clean report can still be isolated.
        if observer and not proof:
            raise SystemExit(f"Stopped after {name}: {err}, see {log}") from err
        print(f"FAILED {name} ({err}), see {log}", file=sys.stderr, flush=True)
        return False
    elapsed = time.monotonic() - start
    detail = f"  {proof[1]} background samples" if proof else ""
    print(f"PASS {name}  {elapsed:.1f}s  {len(images)} PNG{detail}", flush=True)
    return True


def source_checks(exe, folder, materials):
    if not run(exe, folder, "import", ["--headless", "--import"], "", 5400):
        return False
    checks = [
        ("scripts", "script", "SCRIPTS failures=0", 60),
        ("fonts", "font", "missing=0", 100),
        ("terrain", "terrain", "TERRAIN failures=0", 100),
        ("camera", "camera", "CAMERA failures=0", 60),
        ("stride", "stride", "STRIDE failures=0", 60),
        ("trades", "trade", "TRADES failures=0", 60),
        ("sound", "sound", "SOUND failures=0", 60),
    ]
    if materials:
        checks.append(("textures", "texture", "MATERIALS failures=0", 420))
    for name, script, marker, limit in checks:
        flags = [
            "--headless",
            "--audio-driver",
            "Dummy",
            "--script",
            f"res://tests/{script}_check.gd",
        ]
        if not run(exe, folder, name, flags, marker, limit):
            return False
    return True


def application_files(app):
    """Locate the executable and data within one signed application bundle."""
    app = app.expanduser().resolve()
    if sys.platform != "darwin" or app.suffix != ".app":
        raise ValueError("--app requires a local RedWolf.app on macOS")
    info = plistlib.loads((app / "Contents/Info.plist").read_bytes())
    if info.get("CFBundleIdentifier") != "local.redwolf.adventures":
        raise ValueError("Expected a Red Wolf application")
    subprocess.run(
        ["/usr/bin/codesign", "--verify", "--deep", "--strict", app], check=True
    )
    packs = list((app / "Contents/Resources").glob("*.pck"))
    if len(packs) != 1 or not packs[0].is_file():
        raise ValueError(f"Expected one game pack inside {app}")
    name = info.get("CFBundleExecutable")
    if not isinstance(name, str) or not name or Path(name).name != name:
        raise ValueError("Missing application executable name")
    binary = app / "Contents/MacOS" / name
    if not binary.is_file() or not binary.resolve().is_relative_to(app):
        raise ValueError(f"Expected an executable in {app}")
    # Only mirror this known driver setting. Never execute arbitrary settings
    # from a supplied plist. Releases 0.9.1–0.9.8 requested lazy loading.
    settings = info.get("LSEnvironment", {})
    if not isinstance(settings, dict):
        raise ValueError("Expected a dictionary of Mac launch settings")
    loading = settings.get(METAL_LOADING_KEY)
    if loading not in (None, "lazy"):
        raise ValueError("Unsupported Metal shader loading policy")
    return binary, packs[0], loading


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--godot",
        default=os.environ.get(
            "GODOT", str(MAC_EDITOR) if MAC_EDITOR.is_file() else "godot"
        ),
        help="Godot 4.7 editor (4.7.2 recommended)",
    )
    parser.add_argument(
        "--materials",
        action="store_true",
        help="verify lossless data maps and decode both GPU formats of compressed JPGs on CPU",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="include engine resource and shutdown diagnostics in scene logs",
    )
    parser.add_argument(
        "--verify-background",
        action="store_true",
        help="check game window visibility and focus throughout Metal and signed app runs (requires swiftc)",
    )
    parser.add_argument(
        "--app",
        type=Path,
        metavar="RedWolf.app",
        help="verify and use a local Mac build, running its binary for headless routes and its PCK for Metal",
    )
    which = parser.add_mutually_exclusive_group()
    which.add_argument(
        "--turnaround",
        action="store_true",
        help="render the equipped driver and head from four angles, a portrait, expressions and a lighting sweep",
    )
    which.add_argument(
        "--photos",
        choices=PHOTOS,
        nargs="+",
        help="quiet stills without interaction, capped at 12 FPS",
    )
    which.add_argument(
        "--run", choices=ROUTES, nargs="+", help="run the named test(s) in order"
    )
    which.add_argument(
        "--full",
        action="store_true",
        help="run every interaction and visual test sequentially",
    )
    args = parser.parse_args()
    selected = ROUTES if args.full else (args.run or [])
    if args.app and not (args.turnaround or args.photos or selected):
        parser.error("--app needs --turnaround, --photos, --run or --full")
    if args.app and args.materials:
        parser.error("--materials requires the source textures. Omit --app.")
    quiet = (
        camera_flags()
        if args.turnaround or args.photos or set(selected) - {"roads", "rounds", "clearance"}
        else []
    )
    application = None
    if args.app:
        try:
            application = application_files(args.app)
        except (
            OSError,
            ValueError,
            plistlib.InvalidFileException,
            subprocess.CalledProcessError,
        ) as exc:
            parser.error(str(exc))
        print("Signed Mac build", *application[:2], flush=True)
        print("Metal shader loading", application[2] or "default", flush=True)
    exe = application[0] if application and not quiet else shutil.which(args.godot)
    if not exe:
        parser.error("Godot 4.7 not found, use --godot")
    exe = str(Path(exe).resolve())
    # Probe in headless mode first. Never let an older executable ignore
    # the embedded flag and fall back to a regular, focus-taking window.
    version = subprocess.check_output(
        [exe, "--headless", "--version"], text=True, timeout=25
    ).strip()
    if not version.startswith("4.7."):
        parser.error(f"Expected Godot 4.7, got {version}")
    # The initial Metal driver in 4.7 can present an intact HUD with
    # the entire world missing. Upstream fix godotengine/godot#120589.
    if quiet and not re.match(r"4\.7\.[1-9][0-9]*\.stable\.", version):
        parser.error(
            "Godot 4.7.1+ stable is required for Metal. Run python3 tools/macos.py to prepare the project editor."
        )
    folder = Path(tempfile.mkdtemp(prefix="redwolf-check-"))
    print(f"Godot {version}    Logs {folder}", flush=True)
    observer = None
    if args.verify_background and (quiet or application):
        if (
            not shutil.which("swiftc")
            or subprocess.run(
                ["xcode-select", "-p"],
                check=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            ).returncode
        ):
            parser.error("--verify-background needs Apple's Command Line Tools")
        observer = folder / "window_check"
        subprocess.run(
            ["swiftc", ROOT / "tools/window_check.swift", "-o", observer],
            check=True,
        )
    if not application and not source_checks(exe, folder, args.materials or args.full):
        return 1
    debug = ["--verbose"] if args.verbose else []
    if args.turnaround:
        flags = [
            *quiet,
            *debug,
            "--max-fps", "24",
            "--script", "res://tests/turnaround.gd",
            "--", f"--shot-dir={folder / 'shots' / 'turnaround'}",
        ]
        return int(not run(exe, folder, "turnaround", flags, "TURNAROUND failures=0", 300, observer, application))
    if args.photos:
        flags = [
            *quiet,
            *debug,
            "--max-fps",
            "12",
            "--",
            "--survey",
            "--photos",
            *args.photos,
        ]
        return int(
            not run(
                exe,
                folder,
                "photos",
                flags,
                "PHOTOS failures=0",
                300 + len(args.photos) * 145,
                observer,
                application,
            )
        )
    failed = []
    passed = 0
    for index, case in enumerate(selected, 1):
        previous_failures = len(failed)
        if args.full:
            print(f"[{index}/{len(selected)}]", end=" ", flush=True)
        mode = quiet
        if case == "clearance":
            mode = ["--headless", "--max-fps", "12"]
        if case in ("stability", "strand", "roam", "cruise"):
            # Compare the same camera, wave, skeletal and vehicle steps across GPUs.
            mode = [*quiet, "--fixed-fps", "60"]
        if case in ("roads", "rounds"):
            mode = ["--headless", "--fixed-fps", "60"]
        entry = "--drive-check" if case in DRIVES else "--survey"
        args_for_case = (
            [entry, "--" + case] if case in DRIVES + SURVEYS else ["--" + case]
        )
        if len(selected) > 1:
            args_for_case.append(f"--shot-dir={folder / 'shots' / case}")
        marker = (
            "PLAY CHECK" if case == "drive-check" else case.upper()
        ) + " failures=0"
        if case == "close-materials":
            mode = [*quiet, "--script", "res://tests/close_loading.gd"]
            marker = "CLOSE MATERIALS failures=0"
        if case == "startup-check":
            # Exercise closing and relaunching in separate engine processes.
            closing = [
                *quiet,
                *debug,
                "--script",
                "res://tests/close_loading.gd",
                "--",
                "--startup-check",
            ]
            if not run(
                exe,
                folder,
                "close-loading",
                closing,
                "CLOSE LOADING failures=0",
                300,
                observer,
                application,
            ):
                failed.append("close-loading")
            marker = "STARTUP failures=0"
        timeout = 980 if case == "journey" else 450
        if not run(
            exe,
            folder,
            case,
            [*mode, *debug, "--", *args_for_case],
            marker,
            timeout,
            observer,
            application,
        ):
            failed.append(case)
        if len(failed) == previous_failures:
            passed += 1
    if selected:
        print(f"Routes passed {passed}/{len(selected)}", flush=True)
    if failed:
        print("Failed checks", *failed, file=sys.stderr)
    return int(bool(failed))


if __name__ == "__main__":
    raise SystemExit(main())
