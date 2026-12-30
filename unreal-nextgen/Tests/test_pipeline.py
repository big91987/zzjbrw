"""Failure and retry checks on the generated streams and real reference captures."""

import configparser
import json
import math
import plistlib
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "Tools"))
import reservoir
import study


class EngineTests(unittest.TestCase):
    def test_only_runtime_implementation_changes_reuse_cooked_assets(self):
        keys = (
            "Source/Reservoir/Private/ReservoirPawn.cpp",
            "Source/Reservoir/Private/ReservoirPawn.h",
            "Source/Reservoir/Public/ReservoirScene.h",
            "Source/Reservoir/Reservoir.Build.cs",
            "Source/ReservoirEditor/Private/ReservoirArt.cpp",
            "Shaders/Reservoir.hlsl",
            "Config/DefaultInput.ini",
            "SourceArt/source.json",
            "ReservoirFusion.uproject",
        )
        old = dict.fromkeys(keys, "before")
        self.assertFalse(reservoir.runtime_only(old, old))
        for name in keys:
            current = {**old, name: "after"}
            self.assertEqual(reservoir.runtime_only(old, current), name in keys[:2])
            self.assertFalse(reservoir.runtime_only(old, {**current, keys[-1]: "edit"}))
        self.assertFalse(reservoir.runtime_only(old, {**old, "new": "file"}))
        self.assertFalse(reservoir.runtime_only(old, {}))

    def test_cook_version_includes_reflection_and_engine(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            engine = root / "Engine"
            generated = root / "Intermediate/Build/Mac/UnrealGame/Inc/Reservoir/UHT"
            generated.mkdir(parents=True)
            version = engine / "Build/Build.version"
            version.parent.mkdir(parents=True)
            reservoir.dump(version, {"Changelist": 1})
            with patch.object(reservoir, "PROJECT", root):
                self.assertIsNone(reservoir.cook_version(engine))
                file = generated / "Pawn.gen.cpp"
                file.write_text("original registration")
                old = reservoir.cook_version(engine)
                file.write_text("new property")
                self.assertNotEqual(reservoir.cook_version(engine), old)
                file.write_text("original registration")
                self.assertEqual(reservoir.cook_version(engine), old)
                reservoir.dump(version, {"Changelist": 2})
                self.assertNotEqual(reservoir.cook_version(engine), old)
                self.assertIsNone(reservoir.cook_version(engine, legacy=file))

    def test_cached_build_requires_matching_engine_and_archive(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td).resolve()
            engine = root / "Engine"
            version = engine / "Build/Build.version"
            version.parent.mkdir(parents=True)
            reservoir.dump(version, {"Changelist": 1})
            saved = root / "Saved"
            folder = saved / "Builds/20260101-010000"
            name = reservoir.UPROJECT.stem
            app = folder / "Archive/Mac" / (name + ".app")
            exe = app / "Contents/MacOS" / name
            exe.parent.mkdir(parents=True)
            exe.touch(mode=0o755)
            (app / "Contents/Info.plist").write_bytes(
                plistlib.dumps(
                    {"CFBundleExecutable": name, "CFBundleIdentifier": "test." + name}
                )
            )
            state = {
                "application": str(exe.relative_to(saved)),
                "inputs": reservoir.input_fingerprint(),
                "cook": {"engine": reservoir.digest(version), "types": {}},
            }
            reservoir.dump(saved / "built.json", state)
            with patch.object(reservoir, "SAVED", saved):
                self.assertIsNone(reservoir.packaged(engine))
                reservoir.dump(folder / "built.json", state)
                self.assertEqual(reservoir.packaged(engine), exe)
                reservoir.dump(version, {"Changelist": 2})
                self.assertIsNone(reservoir.packaged(engine))
                # The standalone game is still usable without the build toolchain.
                self.assertEqual(reservoir.packaged(), exe)
                reservoir.dump(folder / "built.json", {**state, "inputs": {}})
                self.assertIsNone(reservoir.packaged())

    def test_changed_game_registration_falls_back_to_editor_before_import(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            with (
                patch.object(reservoir, "SAVED", root),
                patch.object(reservoir, "art_inventory", return_value=(set(), "")),
                patch.object(reservoir, "observer", return_value=None),
                patch.object(
                    reservoir,
                    "reusable_content",
                    return_value=(root, {"types": "old"}, "20260101-010000"),
                ),
                patch.object(reservoir, "cook_version", return_value={"types": "new"}),
                patch.object(
                    reservoir, "compile_target", side_effect=[None, ValueError("stop")]
                ) as compile_target,
                patch.object(reservoir, "package_mac") as package,
                self.assertRaisesRegex(ValueError, "stop"),
            ):
                reservoir.build(root, {}, {})
            name = reservoir.UPROJECT.stem
            self.assertEqual(
                [c.args[2] for c in compile_target.call_args_list],
                [name, name + "Editor"],
            )
            package.assert_not_called()

    def test_incremental_failure_preserves_native_assets_and_manifest(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td).resolve()
            saved, baked = root / "Saved", root / "Content/Reservoir"
            saved.mkdir()
            baked.mkdir(parents=True)
            asset = baked / "SM_Scout.uasset"
            asset.write_bytes(b"previous native asset")
            manifest = saved / "built.json"
            manifest.write_text("previous")
            version = {"engine": "unchanged", "types": {}}
            with (
                patch.multiple(reservoir, SAVED=saved, BAKED=baked),
                patch.object(
                    reservoir, "art_inventory", return_value=({asset.name}, "OK")
                ),
                patch.object(
                    reservoir,
                    "reusable_content",
                    return_value=(root, version, "20260101-001000"),
                ),
                patch.object(reservoir, "observer", return_value=None),
                patch.object(reservoir, "compile_target") as compile_game,
                patch.object(reservoir, "cook_version", return_value=version),
                patch.object(
                    reservoir, "package_mac", side_effect=ValueError("sign failed")
                ),
                self.assertRaisesRegex(ValueError, "sign failed"),
            ):
                reservoir.build(root, {}, {})
            compile_game.assert_called_once()
            self.assertEqual(compile_game.call_args.args[2], reservoir.UPROJECT.stem)
            self.assertEqual(manifest.read_text(), "previous")
            self.assertEqual(asset.read_bytes(), b"previous native asset")
            self.assertFalse(list(saved.glob("Builds/*/previous")))
            self.assertFalse(list(saved.glob("Builds/*/incomplete")))

    def test_retired_samples_require_a_matching_movie_and_retired_bundle(self):
        with tempfile.TemporaryDirectory() as td:
            saved = Path(td).resolve() / "Saved"
            name = reservoir.UPROJECT.stem
            archive = saved / "Builds/20260101-010000"
            app = archive / f"Archive/Mac/{name}.app"
            app.mkdir(parents=True)
            current = saved / "Builds/20260102-010000" / f"Archive/Mac/{name}.app"
            current.mkdir(parents=True)
            (saved / current.name).symlink_to(current)
            study_dir = saved / "Studies/20260101-020000"
            frames = study_dir / "frames"
            frames.mkdir(parents=True)
            state = {
                "application": str((app / "Contents/MacOS" / name).relative_to(saved))
            }
            reservoir.dump(archive / "built.json", state)
            video = study_dir / f"{name}-Drive.mp4"
            video.write_bytes(b"original recording")
            sample = frames / "film_0060.png"
            sample.touch()
            reservoir.dump(
                study_dir / "film.json",
                {"build": state, "sha256": reservoir.digest(video)},
            )
            (frames / "film_0180.png").symlink_to(video)
            (frames / "film_0061.png").touch()
            (frames / "user.png").touch()
            with patch.multiple(reservoir, SAVED=saved, STUDIES=saved / "Studies"):
                self.assertEqual(list(reservoir.retired_samples()), [])
                app.rmdir()
                self.assertEqual(
                    list(reservoir.retired_samples()), [(frames, [sample])]
                )
                video.write_bytes(b"changed movie")
                self.assertEqual(list(reservoir.retired_samples()), [])

    def test_build_cleanup_only_lists_retired_generated_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            saved = Path(tmp).resolve() / "Saved"
            name = reservoir.UPROJECT.stem

            def build(ordinal):
                folder = saved / "Builds" / f"20260101-{ordinal:06d}"
                app = folder / "Archive/Mac" / (name + ".app")
                exe = app / "Contents/MacOS" / name
                exe.parent.mkdir(parents=True)
                exe.touch(mode=0o755)
                (app / "Contents/Info.plist").write_bytes(
                    plistlib.dumps(
                        {
                            "CFBundleExecutable": name,
                            "CFBundleIdentifier": "test." + name,
                        }
                    )
                )
                reservoir.dump(
                    folder / "built.json", {"application": str(exe.relative_to(saved))}
                )
                assets = folder / "previous/Meshes"
                assets.mkdir(parents=True)
                (assets / "SM_Stone.uasset").touch()
                return app

            old, rollback, current, newer = map(build, range(1, 5))
            reservoir.dump(saved / "baked-files.json", ["Meshes/SM_Stone.uasset"])
            manifest = saved / "built.json"
            shutil.copyfile(current.parents[2] / "built.json", manifest)
            (saved / current.name).symlink_to(current.relative_to(saved))
            previous = old.parents[2] / "previous"
            with patch.multiple(
                reservoir, SAVED=saved, BAKED_LIST=saved / "baked-files.json"
            ):
                self.assertEqual(
                    list(reservoir.retired_build_outputs()), [old, previous]
                )
                # Even a valid project app must not be removed if a retained signature fails.
                with patch.object(
                    reservoir,
                    "verify_mac_app",
                    side_effect=[None, ValueError("signature")],
                ) as verify:
                    with self.assertRaisesRegex(ValueError, "signature"):
                        reservoir.clean_builds(True)
                    self.assertEqual(
                        [c.args[0] for c in verify.call_args_list], [current, rollback]
                    )
                self.assertTrue(old.exists())
                # A user file in an otherwise ordinary backup must survive.
                note = previous / "Meshes/SM_User.uasset"
                note.touch()
                self.assertEqual(list(reservoir.retired_build_outputs()), [old])
                (old / "Contents/extra").symlink_to(newer)
                self.assertEqual(list(reservoir.retired_build_outputs()), [])
                shutil.copyfile(rollback.parents[2] / "built.json", manifest)
                with self.assertRaisesRegex(ValueError, "must agree"):
                    reservoir.clean_builds(True)
                self.assertTrue(note.exists())
                shutil.copyfile(current.parents[2] / "built.json", manifest)
                installed = saved / "imported"
                (installed / "Meshes").mkdir(parents=True)
                (installed / "Meshes/SM_Stone.uasset").touch()
                failed = saved / "Builds/20260101-000000"
                partial = failed / "incomplete"
                (partial / "Meshes").mkdir(parents=True)
                (partial / "Meshes/SM_Stone.uasset").touch()
                (failed / "bake.log").write_text("-run=ReservoirBake -NullRHI")
                with patch.object(reservoir, "BAKED", installed):
                    self.assertEqual(
                        list(reservoir.retired_build_outputs()),
                        [
                            current.parents[2] / "previous",
                            rollback.parents[2] / "previous",
                            partial,
                        ],
                    )
                    (partial / "unrecognized").touch()
                    self.assertNotIn(partial, list(reservoir.retired_build_outputs()))
                reservoir.dump(manifest, {"application": "/"})
                with self.assertRaisesRegex(ValueError, "must agree"):
                    reservoir.clean_builds(True)

    def test_native_retina_viewport(self):
        settings = configparser.ConfigParser(strict=False)
        settings.read(ROOT / "Config/DefaultEngine.ini")
        self.assertTrue(
            settings.getboolean(
                "/Script/Engine.UserInterfaceSettings",
                "bAllowHighDPIInGameMode",
                fallback=False,
            )
        )
        render = settings["SystemSettings"]
        self.assertEqual(render.getint("r.ScreenPercentage"), 100)
        self.assertEqual(render.getint("r.SecondaryScreenPercentage.GameViewport"), 100)
        self.assertEqual(render.getint("r.DynamicRes.OperationMode"), 0)
        settings.read(ROOT / "Config/DefaultGameUserSettings.ini")
        window = settings["/Script/Engine.GameUserSettings"]
        self.assertEqual(window.getint("ResolutionSizeX"), 1920)
        self.assertEqual(window.getint("ResolutionSizeY"), 1080)
        self.assertFalse(window.getboolean("bUseDynamicResolution", fallback=True))
        template = ROOT / "Build/Mac/Resources/Info.Template.plist"
        self.assertTrue(
            plistlib.loads(template.read_bytes())["NSHighResolutionCapable"]
        )
        self.assertIn(str(template.relative_to(ROOT)), reservoir.input_fingerprint())
        app = reservoir.packaged()
        if app:
            info = plistlib.loads((app.parents[1] / "Info.plist").read_bytes())
            self.assertTrue(info["NSHighResolutionCapable"])

    def test_mouse_is_free_before_the_pawn_spawns(self):
        settings = configparser.ConfigParser(strict=False)
        settings.read(ROOT / "Config" / "DefaultInput.ini")
        viewport = settings["/Script/Engine.InputSettings"]
        self.assertFalse(viewport.getboolean("bCaptureMouseOnLaunch", fallback=True))
        self.assertEqual(viewport["DefaultViewportMouseLockMode"], "DoNotLock")
        self.assertEqual(
            viewport["DefaultViewportMouseCaptureMode"], "CaptureDuringMouseDown"
        )
        self.assertTrue(
            viewport.getboolean("bShouldFlushPressedKeysOnViewportFocusLost")
        )

    def test_vehicle_and_vegetation_retain_material_channels(self):
        scene = reservoir.validate.read_json(reservoir.DATA / "scene.json")
        catalog = reservoir.validate.read_json(reservoir.ART / "materials.json")
        reservoir.validate.check_surface_maps(catalog)
        vehicle = {
            part["material"]
            for model in scene["models"]
            if model["role"] in ("body", "turret", "gun", "shoe", "wheel")
            for part in model["parts"]
            if catalog[part["material"]]["type"] == "Armor"
        }
        self.assertGreaterEqual(len(vehicle), 13)

    def test_missing_surface_details_fail_before_cooking(self):
        catalog = reservoir.validate.read_json(reservoir.ART / "materials.json")
        for family, slot in (
            ("Armor", "Grain"),
            ("Armor", "PlateN"),
            ("Grass", "BladeN"),
            ("Leaves", "Cutout"),
            ("Patina", "NormalMap"),
            ("Bedrock", "Strata"),
        ):
            with self.subTest(family=family, slot=slot):
                spec = next(m for m in catalog.values() if m["type"] == family)
                path = spec["textures"].pop(slot)
                with self.assertRaisesRegex(ValueError, slot):
                    reservoir.validate.check_surface_maps(catalog)
                spec["textures"][slot] = path
                reservoir.validate.check_surface_maps(catalog)
        without_leaves = {k: m for k, m in catalog.items() if m["type"] != "Leaves"}
        with self.assertRaisesRegex(ValueError, "Leaves"):
            reservoir.validate.check_surface_maps(without_leaves)

    def test_acceleration_mesh_and_lake(self):
        app = reservoir.packaged()
        if not app:
            self.skipTest("Bake the current meshes first")
        log = reservoir.bake_log(app).read_text(errors="replace")
        scene = reservoir.validate.read_json(reservoir.DATA / "scene.json")
        lake = next(m for m in scene["models"] if m["role"] == "lake")
        cooked = re.search(r"RESERVOIR_WATER_MESH vertices=(\d+) triangles=(\d+)", log)
        self.assertIsNotNone(cooked)
        self.assertGreater(
            int(cooked[2]), sum(p["indices"] // 3 for p in lake["parts"])
        )
        self.assertIn("RESERVOIR_NORMALS mesh=Spillway_01 ", log)
        self.assertIn("RESERVOIR_NORMALS mesh=Horizon ", log)
        self.assertIn("RESERVOIR_NORMALS mesh=RefCliff_02 ", log)
        station = re.search(
            r"RESERVOIR_STATION shell=(\d+) steel=(\d+) replaced=(\d+) rods=(\d+)", log
        )
        self.assertIsNotNone(station)
        self.assertGreater(int(station[1]), int(station[3]))
        self.assertGreater(int(station[2]), int(station[4]))
        self.assertGreater(min(int(station[3]), int(station[4])), 0)

    def test_cooked_fracture_sources_are_readable(self):
        scene = reservoir.validate.read_json(reservoir.DATA / "scene.json")
        inventory, marker = reservoir.art_inventory(scene)
        self.assertFalse(any("_Fragment_" in p for p in inventory))
        settings = configparser.ConfigParser(strict=False, interpolation=None)
        settings.optionxform = str
        settings.read(ROOT / "Config/DefaultGame.ini")
        expected = {k: float(v) for k, v in settings["Reservoir.Fracture"].items()}
        self.assertEqual(
            set(expected), {"RefFortWall_01", "RefBarrier_01", "RefCrate_01"}
        )
        app = reservoir.packaged()
        if not app:
            self.skipTest("Build the current application to verify breakable meshes")
        log = reservoir.bake_log(app).read_text(errors="replace")
        self.assertIn(marker, log)
        built = {
            name: float(spacing)
            for name, spacing in re.findall(
                r"RESERVOIR_FRACTURE_SOURCE mesh=(\w+) cpu=1 pitch_cm=([\d.]+) triangles=[1-9]\d*",
                log,
            )
        }
        self.assertEqual(expected, built)
        self.assertFalse(list((reservoir.BAKED / "Meshes").glob("*_Fragment_*.uasset")))
        for name in expected:
            self.assertTrue(
                (reservoir.BAKED / "Meshes" / f"SM_{name}.uasset").is_file()
            )

    def test_incomplete_film_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "frames").mkdir()
            with self.assertRaisesRegex(
                ValueError, f"{reservoir.FILM_FRAMES} consecutive"
            ):
                reservoir.encode_film(root)
            self.assertFalse((root / "ReservoirFusion-Drive.mp4").exists())
            with self.assertRaisesRegex(
                ValueError, f"{reservoir.ACTION_FRAMES} consecutive"
            ):
                reservoir.encode_action(root)
            self.assertFalse((root / "ReservoirFusion-Destruction.mp4").exists())

    def test_stream_rejects_missing_truncated_frozen_and_reduced_frames(self):
        from PIL import Image

        stopped = threading.Event()
        stopped.set()
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.multiple(
                reservoir, VIDEO_SIZE=(64, 36), ACTION_FRAMES=2, ACTION_SAMPLES=(0, 1)
            ),
        ):
            root = Path(tmp)
            first = root / "film_0000.png"
            last = root / "film_0001.png"
            Image.new("RGB", (64, 36), "navy").save(first)
            for data, reason in (
                (None, "Missing"),
                (first.read_bytes()[:-1], "truncated"),
                (first.read_bytes(), "Frozen"),
            ):
                if data is not None:
                    last.write_bytes(data)
                with self.assertRaisesRegex(ValueError, reason):
                    list(reservoir.stream_frames(root, "action", stopped))
            Image.new("RGB", (32, 18)).save(last)
            with self.assertRaisesRegex(ValueError, "size"):
                list(reservoir.stream_frames(root, "action", stopped))
            Image.new("RGB", (64, 36), "teal").save(last)
            self.assertEqual(
                list(reservoir.stream_frames(root, "action", stopped)),
                [first.read_bytes(), last.read_bytes()],
            )

    @unittest.skipUnless(
        sys.platform == "darwin" and shutil.which("ffmpeg"), "needs macOS and FFmpeg"
    )
    def test_game_exit_before_first_frame_reports_exit_code(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            frames = root / "frames"
            frames.mkdir()
            log = root / "run.log"
            with self.assertRaisesRegex(ValueError, r"run failed \(17\)"):
                reservoir.command(
                    [sys.executable, "-c", "raise SystemExit(17)"],
                    log,
                    None,
                    timeout=15,
                    capture=reservoir.stream_capture(frames, root, "action"),
                )
            self.assertIn("PROCESS exit=17", log.read_text())
            self.assertFalse((root / "action.json").exists())

    @unittest.skipUnless(
        sys.platform == "darwin" and shutil.which("swiftc") and shutil.which("ffmpeg"),
        "needs the Mac window observer and FFmpeg",
    )
    def test_failed_stream_stops_the_producer(self):
        # A skipped frame must stop an otherwise live producer before it
        # can fill the disk. Exercise the real observer and process supervisor.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            frames = root / "frames"
            frames.mkdir()
            log = root / "run.log"
            producer = (
                "from pathlib import Path\n"
                "import signal, sys\n"
                "Path(sys.argv[1], 'film_0008.png').touch()\n"
                "signal.pause()"
            )
            with self.assertRaisesRegex(ValueError, "truncated viewport frame"):
                reservoir.command(
                    [sys.executable, "-c", producer, frames],
                    log,
                    None,
                    timeout=15,
                    audit=reservoir.observer(root),
                    capture=reservoir.stream_capture(frames, root, "film"),
                )
            self.assertIn("FAILED: viewport encoder stopped", log.read_text())
            self.assertIn("film_0000.png", (root / "capture.failed").read_text())
            self.assertFalse(list(root.rglob("noon.mp4")))

    @unittest.skipUnless(
        shutil.which("ffmpeg") and shutil.which("ffprobe"), "needs FFmpeg"
    )
    def test_stream_keeps_order_and_only_validation_samples(self):
        from PIL import Image

        for mode in ("action", "film"):
            with (
                self.subTest(mode=mode),
                tempfile.TemporaryDirectory() as tmp,
                patch.multiple(
                    reservoir,
                    VIDEO_SIZE=(192, 108),
                    ACTION_FRAMES=6,
                    FILM_FRAMES=6,
                    FILM_VIEW_FRAMES=2,
                    ACTION_SAMPLES=(0, 3, 5),
                    FILM_SAMPLES=(1,),
                ),
            ):
                root = Path(tmp)
                frames = root / "frames"
                frames.mkdir()
                with reservoir.stream_capture(frames, root, mode):
                    for i in range(6):
                        Image.new(
                            "RGB", reservoir.VIDEO_SIZE, (35 * i, 35 * i, 35 * i)
                        ).save(frames / f"film_{i:04d}.png")
                kept = (0, 3, 5) if mode == "action" else (1, 3, 5)
                paths = reservoir.viewport_sequence(
                    frames, 6, reservoir.VIDEO_SIZE, retained=kept
                )
                if mode == "action":
                    movie = root / "action.partial.mp4"
                    reservoir.video_streams(movie, 6)
                    for i in kept:
                        reservoir.check_video_frame(movie, i, [paths[i]])
                else:
                    self.assertFalse(list(root.rglob("noon.mp4")))
                    reservoir.video_streams(root / "drive.partial.mp4", 4)
                    movie = root / "sync.partial.mp4"
                    reservoir.video_streams(movie, 2, paired=True)
                    reservoir.check_video_frame(movie, 1, [paths[5], paths[3]])
                    with self.assertRaisesRegex(ValueError, "differs"):
                        reservoir.check_video_frame(movie, 1, [paths[3], paths[5]])

    @unittest.skipUnless(shutil.which("ffmpeg"), "needs FFmpeg")
    def test_streamed_camera_pair_matches_full_png_sequence(self):
        from PIL import Image

        def decode(movie):
            return subprocess.check_output(
                ["ffmpeg", "-v", "error", "-i", str(movie), "-f", "rawvideo", "-"]
            )

        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.multiple(
                reservoir,
                VIDEO_SIZE=(192, 108),
                FILM_FRAMES=9,
                FILM_VIEW_FRAMES=3,
                FILM_SAMPLES=(0, 1, 2),
            ),
        ):
            root = Path(tmp)
            frames = root / "frames"
            frames.mkdir()
            with reservoir.stream_capture(frames, root, "film"):
                for i in range(9):
                    image = Image.new("RGB", reservoir.VIDEO_SIZE, (25 * i, 105, 205))
                    image.paste((252, 43, 15), (1 + i * 8, 13, 151, 18 + i * 7))
                    image.save(frames / f"film_{i:04d}.png")
            for paired, name, count in ((False, "drive", 6), (True, "sync", 3)):
                reference = root / f"{name}.mp4"
                reservoir.encode_viewport(frames, reference, paired=paired, count=count)
                self.assertEqual(
                    decode(reference), decode(root / f"{name}.partial.mp4")
                )

    def test_independent_build_directory_and_bundle(self):
        self.assertEqual(reservoir.SAVED.resolve().parent, ROOT)
        for source in ("unreal", "unreal-natural"):
            other = ROOT.parent / source
            self.assertNotEqual(ROOT.resolve(), other.resolve())
            self.assertNotIn(reservoir.UPROJECT.stem, ("Reservoir", "ReservoirNatural"))
            original = other / "Saved/built.json"
            if original.is_file():
                old = (
                    original.parent
                    / reservoir.validate.read_json(original)["application"]
                )
                self.assertFalse(reservoir.is_project_app(old))
        this_app = reservoir.packaged()
        if this_app:
            self.assertTrue(reservoir.is_project_app(this_app))

    def test_mac_stage_rejects_xcode_failure_even_if_uat_reports_success(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for error, message in (
                ("rsync: write: No space left on device", "No space left"),
                ("Command CodeSign failed", "failed to sign"),
            ):
                log = (
                    error
                    + "\n** BUILD FAILED **\nSTAGE COMMAND COMPLETED\nBUILD SUCCESSFUL"
                )
                with (
                    patch.object(reservoir, "SAVED", root),
                    patch.object(reservoir, "command", return_value=log) as stage,
                    self.assertRaisesRegex(ValueError, message),
                ):
                    reservoir.package_mac(root, {}, root)
                stage.assert_called_once()
                self.assertIn(
                    "-xcodebuildoptions=UE_SKIP_STAGEDDATA_SYNC=1",
                    stage.call_args.args[0],
                )
                self.assertEqual(list(root.iterdir()), [])

    def test_missing_package_cannot_republish_an_older_bundle(self):
        with tempfile.TemporaryDirectory() as tmp:
            destination = Path(tmp) / "Archive"
            with self.assertRaisesRegex(ValueError, "No self-contained"):
                reservoir.archive_mac_app(destination, "Build succeeded")
            for failure in ("Command CodeSign failed", "** BUILD FAILED **"):
                with self.assertRaisesRegex(ValueError, "Xcode failed"):
                    reservoir.archive_mac_app(
                        destination, failure + "\nBUILD SUCCESSFUL"
                    )
            # Incremental Xcode can print both success lines after signing only
            # the helper, leaving the game resources outside the signature.
            app = ROOT / "Binaries/Mac" / (reservoir.UPROJECT.stem + ".app")
            with self.assertRaisesRegex(ValueError, "did not sign"):
                reservoir.archive_mac_app(
                    destination,
                    f"CodeSign {app}/Contents/Helpers/Worker (in target 'Worker')\n"
                    f"Finalized {app} for running fully self-contained\nBUILD SUCCESSFUL",
                )
            self.assertFalse(destination.exists())

    def test_launcher_download_and_retry(self):
        required = reservoir.validate.read_json(reservoir.UPROJECT)["EngineAssociation"]
        major, minor = map(int, required.split("."))
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / f"UE_{required}"
            pending = root / ".egstore/Pending/install.manifest"
            pending.parent.mkdir(parents=True)
            pending.touch()
            with self.assertRaisesRegex(ValueError, "install pending"):
                reservoir.find_engine([root], required)
            engine = root / "Engine"
            version = engine / "Build/Build.version"
            version.parent.mkdir(parents=True)
            reservoir.dump(
                version,
                {"MajorVersion": major, "MinorVersion": minor, "PatchVersion": 1},
            )
            with self.assertRaisesRegex(ValueError, "install pending"):
                reservoir.find_engine([root], required)
            pending.unlink()
            for location in (root, engine):
                self.assertEqual(
                    reservoir.find_engine([location], required),
                    (engine.resolve(), f"{required}.1"),
                )

    def test_engine_version_must_match_the_project(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            file = root / "Engine/Build/Build.version"
            file.parent.mkdir(parents=True)
            reservoir.dump(
                file, {"MajorVersion": 5, "MinorVersion": 8, "PatchVersion": 0}
            )
            with self.assertRaisesRegex(ValueError, r"UE 5\.8 .*requires UE 5\.9"):
                reservoir.find_engine([root], "5.9")
            self.assertEqual(reservoir.find_engine([root], "5.8")[1], "5.8.0")


class ImportTests(unittest.TestCase):
    def test_interrupted_two_directory_install(self):
        # Use the exported scene in a disposable folder. Deliberately lose the
        # second source directory between export and installation.
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            old = p / "ReservoirData"
            new = p / "incoming"
            old.mkdir()
            new.mkdir()
            for folder in [old, new]:
                shutil.copyfile(reservoir.DATA / "scene.json", folder / "scene.json")
            signature = reservoir.digest(old / "scene.json")
            original = (old / "scene.json").stat().st_ino
            pairs = [(new, old), (p / "missing", p / "SourceArt")]
            with self.assertRaises(FileNotFoundError):
                reservoir.replace_generated(p, pairs)
            self.assertEqual((old / "scene.json").stat().st_ino, original)
            self.assertEqual(reservoir.digest(old / "scene.json"), signature)
            self.assertTrue((new / "scene.json").is_file())
            (p / "missing").mkdir()
            shutil.copyfile(
                reservoir.ART / "materials.json", p / "missing" / "materials.json"
            )
            reservoir.replace_generated(p, pairs)
            self.assertTrue((p / "SourceArt" / "materials.json").is_file())
            self.assertNotEqual((old / "scene.json").stat().st_ino, original)

    def test_do_not_overwrite_unrelated_content(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            new, old = p / "incoming", p / "existing"
            old.mkdir()
            new.mkdir()
            extra = old / "notes.txt"
            extra.write_text("keep")
            with self.assertRaisesRegex(ValueError, "Unexpected files"):
                reservoir.replace_generated(p, [(new, old)])
            self.assertEqual(extra.read_text(), "keep")

    def test_complete_native_inventory(self):
        doc = reservoir.validate.read_json(reservoir.DATA / "scene.json")
        inventory, _ = reservoir.art_inventory(doc)
        self.assertIn("Meshes/SM_Watershed.uasset", inventory)
        self.assertIn("Materials/M_Reservoir.uasset", inventory)
        self.assertIn("Materials/M_Face.uasset", inventory)
        self.assertIn("Materials/M_SmokePlume.uasset", inventory)
        self.assertIn("Materials/M_Beam.uasset", inventory)
        for leaf in ("fir_alpha", "apple_alpha"):
            self.assertTrue(any(leaf in path for path in inventory))
        self.assertIn("Materials/M_Leaves.uasset", inventory)
        self.assertIn("Materials/M_Armor.uasset", inventory)
        self.assertIn("Textures/T_SurfaceField.uasset", inventory)
        self.assertIn("Textures/T_Aerosol.uasset", inventory)
        for atlas in ("WaterWaveN", "WaterNoise", "BlastVolume"):
            self.assertNotIn(f"Textures/T_{atlas}.uasset", inventory)
        for obsolete in (
            "Glow",
            "TargetTriplanar",
            "BlastCloud",
            "MuzzleStar",
            "CraterDecal",
        ):
            self.assertNotIn(f"Materials/M_{obsolete}.uasset", inventory)
        self.assertEqual(len(inventory), len({p.casefold() for p in inventory}))
        catalog = reservoir.validate.read_json(reservoir.ART / "materials.json")
        for kind in {m["type"] for m in catalog.values()}:
            self.assertTrue((ROOT / "Shaders" / (kind + ".hlsl")).is_file(), kind)

    def test_finish_and_texture_import(self):
        catalog = reservoir.validate.read_json(reservoir.ART / "materials.json")
        roles = {"srgb": set(), "normals": set(), "masks": set(), "hdr": set()}
        for spec in catalog.values():
            for slot, name in spec["textures"].items():
                if slot == "Panorama":
                    channel = "hdr"
                elif slot in ("ARM", "Rough", "Grain", "Rust", "Cutout"):
                    channel = "masks"
                elif slot in ("NormalMap", "Fissure", "Bump") or slot.endswith("N"):
                    channel = "normals"
                else:
                    channel = "srgb"
                roles[channel].add(name)
        self.assertEqual(
            len(set().union(*roles.values())), sum(map(len, roles.values()))
        )
        self.assertTrue(any("_metal" in path for path in roles["srgb"]))
        self.assertIn("textures/rust_coarse_01/roughness.jpg", roles["masks"])
        self.assertIn("textures/rust_coarse_01/albedo.jpg", roles["srgb"])
        app = reservoir.packaged()
        if not app:
            self.skipTest("Bake the current project to check UE's imported channels")
        log = reservoir.bake_log(app).read_text(errors="replace")
        bases = re.findall(
            r"RESERVOIR_NORMALS mesh=(\w+) vertices=(\d+) invalid=(\d+) uv=([01])", log
        )
        scene = reservoir.validate.read_json(reservoir.DATA / "scene.json")
        inventory, _ = reservoir.art_inventory(scene)
        expected = [
            Path(f).stem.removeprefix("SM_")
            for f in inventory
            if f.startswith("Meshes/")
        ]
        self.assertCountEqual([row[0] for row in bases], expected)
        self.assertEqual({item[3] for item in bases}, {"0", "1"})
        self.assertEqual(
            [name for name, n, bad, _ in bases if not int(n) or int(bad)], []
        )
        counts = " ".join(f"{k}={len(v)}" for k, v in roles.items())
        self.assertTrue("RESERVOIR_TEXTURES " + counts in log, counts)


class ReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scene = reservoir.validate.read_json(reservoir.DATA / "scene.json")
        cls.folder = max(p.parent for p in reservoir.STUDIES.glob("*/reference.log"))

    def test_camera_and_viewport_match(self):
        result = study.reference(self.folder, self.scene)
        self.assertEqual(sum(r["n"] for r in result.values()), 600)
        with tempfile.TemporaryDirectory() as tmp:
            study.report(Path(tmp), {"godot": result})
            actual = json.loads((Path(tmp) / "results.json").read_text())
        self.assertEqual(set(actual["results"]), {"godot"})
        self.assertNotIn("change_in_median_frame_time_pct", actual)

    def test_wrong_camera_is_rejected(self):
        wrong = dict(self.scene)
        wrong["scout"] = {**wrong["scout"], "fov": wrong["scout"]["fov"] + 1}
        with self.assertRaisesRegex(ValueError, "Godot framing"):
            study.reference(self.folder, wrong)

    def test_aborted_capture_is_rejected(self):
        data = (self.folder / "shots/reference/ridge.png").read_bytes()
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "incomplete.png"
            file.write_bytes(data[: len(data) // 2])
            with self.assertRaisesRegex(ValueError, "truncated PNG"):
                study.screenshot(file)

    def test_missing_frames_are_rejected(self):
        rows = {}
        for line in (self.folder / "reference.log").read_text().splitlines():
            if line.startswith("SERIES "):
                _, key, data = line.split(" ", 2)
                rows[key] = json.loads(data)
        rows["shore_pan"].pop()
        with self.assertRaisesRegex(ValueError, "shore_pan"):
            study.summarize(rows)


class PlayTests(unittest.TestCase):
    def test_gate_spray_requires_motion_and_non_emitting_mist(self):
        sample = "RESERVOIR_SPRAY drops=128 rising=37 volumes=1 hot=0 extinction=35.2\n"
        self.assertEqual(study.gate_spray(sample * 2)[1]["rising"], 37)
        with self.assertRaisesRegex(ValueError, "spray"):
            study.gate_spray(sample)
        for field, value in (
            ("37", "0"),
            ("37", "129"),
            ("volumes=1", "volumes=0"),
            ("hot=0", "hot=1"),
            ("35.2", "0"),
        ):
            with self.assertRaisesRegex(ValueError, "spray"):
                study.gate_spray(sample + sample.replace(field, value))

    def test_rock_cut_requires_backing_water_mass_and_support(self):
        log = """
RESERVOIR_ROCK_PREPARED ready=1
RESERVOIR_BREAK mesh=SM_Stone pieces=12 mass_kg=250.00
RESERVOIR_CUT_SURFACE vertices=100 matched=100 outside=0
RESERVOIR_ROCK_COST split_ms=0.05 bodies_ms=18.40 water_ms=5.00 radius_cm=94.000
RESERVOIR_ROCK_BREAK mesh=SM_Stone repeat=0 pieces=12 remaining=1 flooded=4 at_cm=122,-450,125 water_cm=80 ms=23.45
RESERVOIR_BREAK mesh=SM_Stone pieces=7 mass_kg=130.00
RESERVOIR_CUT_SURFACE vertices=106 matched=105 outside=0
RESERVOIR_ROCK_COST split_ms=21.43 bodies_ms=20.00 water_ms=10.50 radius_cm=89.127
RESERVOIR_ROCK_BREAK mesh=SM_Stone repeat=1 pieces=7 remaining=1 flooded=0 at_cm=176,-450,125 water_cm=80 ms=51.93
RESERVOIR_FRAGMENT_SUPPORT partial=3 supported=3 direct=12 linked=2 probe_cm=1.50 submerged=11 pieces=19 mass_kg=380.00
RESERVOIR_ROCK_RESET restored=1
RESERVOIR_ROCK_PROBES_BEGIN
RESERVOIR_CUT_SURFACE vertices=110 matched=110 outside=0
RESERVOIR_ROCK_BREAK mesh=SM_Stone repeat=0 pieces=12 remaining=1 flooded=4
RESERVOIR_ROCK_BREAK mesh=SM_A repeat=0 pieces=3 remaining=0 flooded=0
RESERVOIR_ROCK_BREAK mesh=SM_B repeat=0 pieces=2 remaining=0 flooded=0
RESERVOIR_ROCK_RESET restored=3
RESERVOIR_ROCK_PROBES models=3 whole=2 partial=1 collidable=9 dynamic=17"""
        take = [
            {"frame": 30, "shot": 1},
            {"frame": 110, "shot": 1},
            {"frame": 226, "shot": 0, "moved": 18, "entries": 15},
        ]
        self.assertEqual(study.rock_damage(log, take)["separation_cm"], 54)
        self.assertEqual(study.rock_damage(log, take)["matched_cut_vertices"], 315)
        self.assertEqual(study.rock_damage(log, take)["ready"], 1)
        self.assertEqual(study.rock_damage(log, take)["radius_cm"], [94, 89.127])
        prior = "RESERVOIR_NO_SUPPORT body=slab\nRESERVOIR_SHORE_SINK wet=6\n"
        self.assertEqual(study.rock_damage(prior + log, take)["supported"], 3)
        with self.assertRaisesRegex(ValueError, "unsupported rock fragments"):
            study.rock_damage("RESERVOIR_NO_SUPPORT body=chip\n" + log, take)
        for old, new in (
            ("vertices=106", "vertices=800"),
            ("outside=0", "outside=1"),
            ("matched=110", "matched=111"),
            ("RESERVOIR_CUT_SURFACE vertices=100", "MISSING"),
            ("whole=2", "whole=0"),
            ("dynamic=17", "dynamic=16"),
            ("SM_A", "SM_B"),
            ("restored=3", "restored=2"),
            ("collidable=9", "collidable=2"),
            ("repeat=1", "repeat=0"),
            ("split_ms=21.43", "omitted"),
            ("bodies_ms=20.00", "bodies_ms=123.00"),
            ("radius_cm=89", "radius_cm=189"),
            ("remaining=1", "remaining=0"),
            ("flooded=4", "flooded=0"),
            ("at_cm=176", "at_cm=122"),
            ("supported=3", "supported=2"),
            ("direct=12", "direct=0"),
            ("linked=2", "linked=21"),
            ("submerged=11", "submerged=19"),
            ("mass_kg=380", "mass_kg=200"),
            ("restored=1", "restored=0"),
        ):
            with self.subTest(field=old), self.assertRaises(ValueError):
                study.rock_damage(log.replace(old, new), take)
        with self.assertRaises(ValueError):
            study.rock_damage(log, take[1:])

    def test_liquid_requires_pressure_transfer_and_upwelling(self):
        trace = (
            "RESERVOIR_FLIP particles=24960 rising=164 down=712 before=230.15 after=2.70 "
            "vertices=84213 triangles=170104 passed_m3=5.86"
        )
        self.assertEqual(study.liquid_surface(trace)["rising"], 164)
        for bad in (
            "",
            trace.replace("rising=164", "rising=0"),
            trace.replace("down=712", "down=0"),
            trace.replace("after=2.70", "after=201"),
            trace.replace("triangles=170104", "triangles=0"),
            trace.replace("passed_m3=5.86", "passed_m3=0"),
        ):
            with self.assertRaisesRegex(ValueError, "inactive liquid"):
                study.liquid_surface(bad)

    def test_suspended_rock_and_partially_sunk_debris_are_rejected(self):
        rock = "RESERVOIR_ROCK_SUPPORT checked=55 seated=8 gap_cm=0.00"
        self.assertEqual(study.rock_support(rock)["lowered"], 8)
        for case in ("", rock.replace("0.00", "4.20"), rock.replace("55", "0")):
            with self.assertRaisesRegex(ValueError, "suspended"):
                study.rock_support(case)
        drop = "RESERVOIR_SINK pieces=12 sunk=12 mass_kg=1150.000 depth_cm=154.28"
        self.assertEqual(study.concrete_drop(drop)["sunk"], 12)
        for case in (
            "",
            drop.replace("sunk=12", "sunk=11"),
            drop.replace("1150", "1050"),
            drop.replace("154.28", "0.05"),
        ):
            with self.assertRaisesRegex(ValueError, "concrete fragments"):
                study.concrete_drop(case)
        near = (
            "RESERVOIR_SHORE_SINK wet=6 submerged=3 mass_kg=24.5 max_depth_cm=21.2\n"
            "RESERVOIR_SHORE_SUPPORT partial=3 supported=3 direct=4 linked=1 probe_cm=1.50"
        )
        self.assertEqual(study.shore_contact(near, 6)["submerged"], 3)
        self.assertEqual(study.shore_contact(near, 6)["supported"], 3)
        later = "\nRESERVOIR_ROCK_BREAK mesh=cliff\nRESERVOIR_NO_SUPPORT body=chip"
        self.assertEqual(study.shore_contact(near + later, 6)["supported"], 3)
        for case in (
            near.splitlines()[0],
            near.replace("supported=3", "supported=2"),
            near.replace("1.50", "9.00"),
            near.replace("direct=4", "direct=0"),
            near + "\nRESERVOIR_NO_SUPPORT",
        ):
            with self.assertRaisesRegex(ValueError, "missing a path"):
                study.shore_contact(case, 6)
        for case in ("", near.replace("=3 ", "=0 "), near.replace("wet=6", "wet=4")):
            with self.assertRaisesRegex(ValueError, "submerged concrete"):
                study.shore_contact(case, 6)

    def play_log(self, supported=1):
        return (
            "LogViewport: Display: Player bShowMouseCursor Changed, False -> True\n"
            f"RESERVOIR_HWRT supported={supported} requested=1 enabled={supported}\n"
            'r.Water.SingleLayer.Reflection = "1"\n'
            'r.Water.SingleLayer.Reflection.Denoising = "1"\n'
            'r.Shadow.Virtual.Enable = "1"\n'
            'r.Water.SingleLayer.ShadersSupportVSMFiltering = "1"\n'
            'r.Water.SingleLayer.VSMFiltering = "1"\n'
            f'r.RayTracing.Enable = "{supported}"\n'
            f'r.Lumen.HardwareRayTracing = "{supported}"\n'
            'r.Lumen.HardwareRayTracing.LightingMode = "1"\n'
            'r.RayTracing.NumAlwaysResidentLODs = "0"\n'
            'r.RayTracing.ResidentGeometryMemoryPoolSizeInMB = "1024"\n'
            'r.ScreenPercentage = "100"\n'
            'r.SecondaryScreenPercentage.GameViewport = "100"\n'
            'r.DynamicRes.OperationMode = "0"\n'
            'r.AntiAliasingMethod = "4"\n'
            'r.TSR.History.ScreenPercentage = "200"\n'
            'r.Lumen.Reflections.DownsampleFactor = "1"\n'
        )

    def test_preparation_belongs_to_the_wall_hit_by_the_shell(self):
        wall = (
            "RESERVOIR_CUT_TIMING cells=27 predicted=1 ready=0\n"
            "RESERVOIR_BREAK mesh=SM_RefFortWall_01 pieces=26 mass_kg=520 ms=4.2\n"
        )
        crate = wall.replace("FortWall", "Crate").replace("ready=0", "ready=1")
        indirect = wall.replace("predicted=1", "predicted=0")
        cuts = study.wall_cuts(indirect + wall + crate)
        self.assertEqual(len(cuts), 2)
        self.assertFalse(cuts[0]["predicted"])
        self.assertEqual(
            cuts[1], {"predicted": True, "ready": False, "pieces": 26, "break_ms": 4.2}
        )
        for log in (
            crate,
            wall + indirect,
            indirect.replace("ready=0", "ready=1"),
            wall.splitlines()[0],
        ):
            with self.subTest(log=log), self.assertRaises(ValueError):
                study.wall_cuts(log)

    def test_settling_requires_a_surviving_stone_to_move_again(self):
        first = "RESERVOIR_SETTLING shot=1 loose=73 sleeping=29 moved_again=0\n"
        second = "RESERVOIR_SETTLING shot=2 loose=106 sleeping=46 moved_again=17\n"
        self.assertEqual(study.settling(first + second)[1]["moved_again"], 17)
        for log in (
            first,
            second + first,
            first + first + second,
            first.replace("sleeping=29", "sleeping=74") + second,
            first + second.replace("sleeping=46", "sleeping=0"),
            first + second.replace("moved_again=17", "moved_again=0"),
            first + second.replace("moved_again=17", "moved_again=30"),
            first + second.replace("loose=106 sleeping=46", "loose=12 sleeping=3"),
        ):
            with self.subTest(log=log), self.assertRaises(ValueError):
                study.settling(log)

    def test_ray_tracing_includes_new_geometry(self):
        log = self.play_log()
        with self.assertRaisesRegex(ValueError, "missing ray traced geometry"):
            study.check_play_settings(
                log
                + "Dynamic ray tracing instance skipped because geometry is evicted."
            )
        with self.assertRaisesRegex(ValueError, "ResidentGeometryMemoryPoolSizeInMB"):
            study.check_play_settings(log.replace("1024", "400"))
        with self.assertRaisesRegex(ValueError, "valid body"):
            study.check_play_settings(
                log + "RESERVOIR_CUT_REJECTED SM_RefFortWall_01 secondary=0"
            )

    def test_native_scene_and_temporal_history(self):
        log = (
            "TemporalSuperResolution(sg.AntiAliasingQuality=3) 3840x2160 -> 3840x2160\n"
            "TSR UpdateHistory(#7 Quality=Epic 16bit R11G11B10) 7680x4320\n"
        )
        self.assertEqual(reservoir.VIDEO_SIZE, (3840, 2160))
        study.check_native_view(log, 3840, 2160)
        for broken in (
            "",
            log.replace("3840x2160", "2880x1620", 1),
            log.replace("7680x4320", "3840x2160"),
            log + log.replace("3840x2160", "1600x900"),
        ):
            with self.subTest(broken=broken), self.assertRaises(ValueError):
                study.check_native_view(broken, 3840, 2160)

    def test_recording_rejects_a_low_resolution_source(self):
        from PIL import Image

        with tempfile.TemporaryDirectory() as tmp:
            frames = Path(tmp)
            Image.new("RGB", (1600, 900)).save(frames / "film_0000.png")
            with self.assertRaisesRegex(ValueError, "3840x2160"):
                reservoir.viewport_sequence(frames, 1)
            Image.new("RGB", reservoir.CHECK_SIZE).save(frames / "film_0000.png")
            self.assertEqual(
                reservoir.viewport_sequence(frames, 1, reservoir.CHECK_SIZE),
                [frames / "film_0000.png"],
            )
            with self.assertRaisesRegex(ValueError, "3840x2160"):
                reservoir.viewport_sequence(frames, 1)

    def test_opening_rate_requires_all_timed_frames(self):
        log = (
            "LogChartCreation: 120 frames collected over 8.00 seconds, "
            "disregarding 0.00 seconds (0 frames) for a 15.00 FPS average"
        )
        self.assertEqual(
            study.opening_speed(log),
            {"frames": 120, "seconds": 8.0, "fps": 15.0},
        )
        for broken in (
            "",
            log + "\n" + log,
            log.replace("120 frames", "119 frames"),
            log.replace("(0 frames)", "(1 frames)"),
            log.replace("15.00 FPS", "30.00 FPS"),
        ):
            with self.subTest(broken=broken), self.assertRaises(ValueError):
                study.opening_speed(broken)

    def test_gpu_report_needs_all_inclusive_samples(self):
        def block(i):
            return f"GPU Profile for Frame {i} - Graphics pipeline 0 - GPU 0\n0.000 ms ┃ 34.251 ms ┃ <root>\n"

        partial = "".join(block(i) for i in range(1, 5))
        for log in (
            partial,
            partial + block(4),
            partial + block(5).replace("34.251", "0.000"),
        ):
            with self.assertRaises(ValueError):
                study.graphics_frames(log)
        self.assertEqual(
            study.graphics_frames(partial + block(5))[-1], {"frame": 5, "gpu": 34.251}
        )

    def test_capture_only_while_holding_a_button(self):
        log = self.play_log()
        with self.assertRaisesRegex(ValueError, "pointer"):
            study.check_play_settings(re.sub(r".*bShowMouseCursor.*\n", "", log))
        log += (
            "LogViewport: Display: Viewport MouseLockMode Changed, DoNotLock -> LockOnCapture\n"
            "LogViewport: Display: Viewport HideCursorDuringCapture Changed, False -> True\n"
            "LogViewport: Display: Viewport MouseCaptureMode Changed, CaptureDuringMouseDown -> NoCapture\n"
            "LogViewport: Display: Viewport MouseCaptureMode Changed, NoCapture -> CaptureDuringMouseDown\n"
        )
        self.assertTrue(study.check_play_settings(log))
        for change in (
            "Viewport MouseLockMode Changed, DoNotLock -> LockInFullscreen",
            "Viewport MouseLockMode Changed, DoNotLock -> LockAlways",
            "Viewport MouseCaptureMode Changed, CaptureDuringMouseDown -> CapturePermanently_IncludingInitialMouseDown",
            "Player bShowMouseCursor Changed, True -> False",
        ):
            with (
                self.subTest(change=change),
                self.assertRaisesRegex(ValueError, "pointer"),
            ):
                study.check_play_settings(log + "LogViewport: Display: " + change)

    def test_planar_render_or_disabled_water_is_rejected(self):
        settings = self.play_log()
        self.assertTrue(study.check_play_settings(settings))
        with self.assertRaisesRegex(ValueError, "planar capture"):
            study.check_play_settings(
                settings + "Running UpdatePlanarReflectionContents_RenderThread."
            )
        with self.assertRaisesRegex(ValueError, "SingleLayer.Reflection"):
            study.check_play_settings(
                settings.replace('Reflection = "1"', 'Reflection = "0"')
            )
        for key, full, reduced in (
            ("r.ScreenPercentage", 100, 75),
            ("r.SecondaryScreenPercentage.GameViewport", 100, 50),
            ("r.TSR.History.ScreenPercentage", 200, 100),
            ("r.AntiAliasingMethod", 4, 0),
            ("r.DynamicRes.OperationMode", 0, 2),
            ("r.Lumen.Reflections.DownsampleFactor", 1, 2),
        ):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, key):
                study.check_play_settings(
                    settings.replace(f'{key} = "{full}"', f'{key} = "{reduced}"')
                )
        with self.assertRaisesRegex(ValueError, "VSMFiltering"):
            study.check_play_settings(
                settings.replace('VSMFiltering = "1"', 'VSMFiltering = "0"')
            )

    def test_hardware_and_software_fallback_recover(self):
        for supported in (0, 1):
            settings = self.play_log(supported)
            self.assertEqual(study.check_play_settings(settings), bool(supported))
            settings += f"RESERVOIR_HWRT supported={supported} requested=0 enabled=0\n"
            with self.assertRaisesRegex(ValueError, "recovery"):
                study.check_play_settings(settings, switches=True)
            settings += f"RESERVOIR_HWRT supported={supported} requested=1 enabled={supported}\n"
            self.assertEqual(
                study.check_play_settings(settings, switches=True), bool(supported)
            )

    def test_ray_tracing_capability_alone_does_not_prove_lumen_is_enabled(self):
        log = self.play_log()
        with self.assertRaisesRegex(ValueError, "HardwareRayTracing"):
            study.check_play_settings(
                log.replace('HardwareRayTracing = "1"', 'HardwareRayTracing = "0"')
            )
        with self.assertRaisesRegex(ValueError, "LightingMode"):
            study.check_play_settings(
                log.replace('LightingMode = "1"', 'LightingMode = "0"')
            )
        with self.assertRaisesRegex(ValueError, "selection"):
            study.check_play_settings(log.replace("enabled=1", "enabled=0"))

    def test_driving_recording(self):
        if not reservoir.packaged():
            self.skipTest("Build the game before recording a drive")
        state = reservoir.validate.read_json(reservoir.SAVED / "built.json")
        films = [
            p
            for p in reservoir.STUDIES.glob("*/film.json")
            if reservoir.validate.read_json(p)["build"] == state
        ]
        if not films:
            self.skipTest("Record a driving take with reservoir.py film")
        folder = max(films).parent
        report = reservoir.validate.read_json(folder / "film.json")
        frames = folder / "frames"
        length = reservoir.FILM_VIEW_FRAMES
        self.assertEqual(report["takes"], study.driving_takes(frames, length))
        self.assertEqual(
            [(take["camera"], take["weather"]) for take in report["takes"]],
            [("rear", 0), ("side", 1), ("side", 0)],
        )
        self.assertEqual(int(report["streams"][0]["nb_read_frames"]), 2 * length)
        self.assertEqual(int(report["paired"]["streams"][0]["nb_read_frames"]), length)
        self.assertEqual(
            [
                (s["width"], s["height"])
                for s in (report["streams"][0], report["paired"]["streams"][0])
            ],
            [(3840, 2160), (3840, 1080)],
        )
        study.check_native_view(
            (frames / "run.log").read_text(errors="replace"), *reservoir.VIDEO_SIZE
        )
        movie = folder / "ReservoirFusion-Drive.mp4"
        self.assertEqual(report["sha256"], reservoir.digest(movie))
        self.assertEqual(
            report["paired"]["sha256"],
            reservoir.digest(folder / "ReservoirFusion-Sync.mp4"),
        )
        if shutil.which("ffmpeg"):
            paired = folder / "ReservoirFusion-Sync.mp4"
            frame = reservoir.FILM_SAMPLES[0]
            noon = frames / f"film_{length + frame:04d}.png"
            sunset = frames / f"film_{2 * length + frame:04d}.png"
            reservoir.check_video_frame(paired, frame, [sunset, noon])
            with self.assertRaisesRegex(ValueError, "differs from"):
                reservoir.check_video_frame(paired, frame, [noon, sunset])
        # Reuse the measured rows, then break one property per case.
        original = (frames / "drive.csv").read_text().splitlines()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "drive.csv"
            parked = original[:]
            parked[2] = parked[1].replace("0,0,", "1,0,", 1)
            path.write_text("\n".join(parked))
            with self.assertRaisesRegex(ValueError, "stalled"):
                study.driving_takes(path.parent, length)
            for field in ("cam_x_cm", "cam_yaw", "fov_deg"):
                with self.subTest(field=field):
                    rows = [line.split(",") for line in original]
                    row = rows[2 * length + 1]
                    col = rows[0].index(field)
                    row[col] = str(float(row[col]) + 1)
                    path.write_text("\n".join(",".join(r) for r in rows))
                    with self.assertRaisesRegex(ValueError, "cameras diverged"):
                        study.driving_takes(path.parent, length)
            rows = [line.split(",") for line in original]
            for row in rows[1:]:
                row[7:9] = rows[1][7:9]
            path.write_text("\n".join(",".join(row) for row in rows))
            with self.assertRaisesRegex(ValueError, "left track"):
                study.driving_takes(path.parent, length)

    def test_collision_and_fragment_recording(self):
        reports = [
            f
            for f in reservoir.STUDIES.glob("*/action.json")
            if reservoir.validate.read_json(f)["build"]["inputs"]
            == reservoir.input_fingerprint()
        ]
        if not reports:
            self.skipTest("Record an action take to check the live scene")
        report = max(reports)
        folder = report.parent
        frames = folder / "frames"
        data = reservoir.validate.read_json(report)
        video = folder / "ReservoirFusion-Destruction.mp4"
        stream = data["streams"][0]
        self.assertEqual((stream["width"], stream["height"]), reservoir.VIDEO_SIZE)
        study.check_native_view(
            (frames / "run.log").read_text(errors="replace"), *reservoir.VIDEO_SIZE
        )
        self.assertEqual(data["sha256"], reservoir.digest(video))
        self.assertEqual(data["measurements"], study.action_takes(frames))
        self.assertGreater(data["measurements"]["shore_contact"]["submerged"], 0)
        shore = data["measurements"]["shore_contact"]
        self.assertEqual(shore["partly_submerged"], shore["supported"])
        rock = data["measurements"]["rock_damage"]
        self.assertEqual(rock["partly_submerged"], rock["supported"])
        self.assertEqual(len(rock["shots"]), 2)
        self.assertGreater(rock["opened_cells"], 0)
        original = (frames / "action.csv").read_text().splitlines()
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "action.csv"
            shutil.copyfile(frames / "run.log", target.parent / "run.log")
            for key, reason in (
                ("speed_m_s", "parked"),
                ("support_lost", "collapse"),
                ("pushed", "vehicle contact"),
                ("wood_wet", "entry"),
                ("concrete_wet", "entry"),
                ("wall_kg", "mass"),
                ("wall_travel_cm", "without displacement"),
                ("wall_moved", "without displacement"),
                ("wall_added", "missing pieces"),
                ("wall_impacts", "impact breakup"),
                ("wall_small_moved", "moving chips"),
                ("wall_large_moved", "moving chips"),
                ("prop_travel_cm", "did not move"),
            ):
                with self.subTest(key=key):
                    rows = [line.split(",") for line in original]
                    index = rows[0].index(key)
                    for row in rows[1:]:
                        row[index] = "0"
                    target.write_text("\n".join(",".join(row) for row in rows))
                    with self.assertRaisesRegex(ValueError, reason):
                        study.action_takes(target.parent)
            rows = [line.split(",") for line in original]
            rows[-1][rows[0].index("below_bed_cm")] = "100"
            target.write_text("\n".join(",".join(row) for row in rows))
            with self.assertRaisesRegex(ValueError, "under ground"):
                study.action_takes(target.parent)
            target.write_text("\n".join(original))
            log = target.parent / "run.log"
            source = log.read_text(errors="replace")
            log.write_text(source.replace("substeps=1", "substeps=0"))
            with self.assertRaisesRegex(ValueError, "substepping"):
                study.action_takes(target.parent)
            log.write_text(re.sub(r"max_dt=[\d.]+", "max_dt=0.0083333", source))
            with self.assertRaisesRegex(ValueError, "substepping"):
                study.action_takes(target.parent)
            log.write_text(source + "\nRESERVOIR_CUT_REJECTED\n")
            with self.assertRaisesRegex(ValueError, "fracture mesh"):
                study.action_takes(target.parent)
            log.write_text(
                source
                + "\nRESERVOIR_TERRAIN_CONTACT body=chip below_cm=30.000 depth_cm=30.500\n"
            )
            with self.assertRaisesRegex(ValueError, "before contact resolution"):
                study.action_takes(target.parent)
            log.write_text(source.replace("RESERVOIR_MINERAL_HIT", "OMITTED"))
            with self.assertRaisesRegex(ValueError, "mineral surface"):
                study.action_takes(target.parent)
            log.write_text(source.replace("mass_kg=", "mass_kg=1"))
            with self.assertRaisesRegex(ValueError, "mass changed"):
                study.action_takes(target.parent)
            for field, replacement in (("fill", "1.00"), ("inclined", "0")):
                with self.subTest(field=field):
                    log.write_text(
                        re.sub(rf" {field}=[\d.]+", f" {field}={replacement}", source)
                    )
                    with self.assertRaisesRegex(ValueError, "irregular convex"):
                        study.action_takes(target.parent)
            log.write_text(source.replace("RESERVOIR_REBREAK", "OMITTED"))
            with self.assertRaisesRegex(ValueError, "impact breakup"):
                study.action_takes(target.parent)
            log.write_text(source.replace("rubble=1", "rubble=0"))
            with self.assertRaisesRegex(ValueError, "landing on rubble"):
                study.action_takes(target.parent)
            log.write_text(re.sub(r"impact_cm_s=[\d.]+", "impact_cm_s=0", source))
            with self.assertRaisesRegex(ValueError, "impact breakup"):
                study.action_takes(target.parent)

    def test_current_resolution_profile(self):
        inputs = reservoir.input_fingerprint()
        reports = [
            p
            for p in reservoir.STUDIES.glob("*/profile.json")
            if reservoir.validate.read_json(p)["build"]["inputs"] == inputs
        ]
        if not reports:
            self.skipTest("Run reservoir.py profile to time the current build")
        path = max(reports)
        views = reservoir.validate.read_json(path)["views"]
        self.assertEqual(set(views), {"1600", "1920", "2560", "3840"})
        for width, view in views.items():
            with self.subTest(width=width):
                size = [int(width), int(width) * 9 // 16]
                self.assertEqual(view["viewport"], size)
                log = (path.parent / width / "run.log").read_text(errors="replace")
                self.assertEqual(log.splitlines()[0], "PROCESS priority=inherited")
                study.check_play_settings(log)
                study.check_native_view(log, *size)
                study.screenshot(path.parent / view["picture"], *size)
                self.assertEqual(view["samples"], study.graphics_frames(log))
                self.assertEqual(view["play"], study.opening_speed(log))
                self.assertTrue(view["audit"])
                self.assertEqual(view["audit"], reservoir.CLEAN.findall(log))

    def test_current_play_review(self):
        from PIL import Image

        exe = reservoir.packaged()
        if not exe:
            self.skipTest("Build the current Mac application first")
        state = reservoir.validate.read_json(reservoir.SAVED / "built.json")
        folders = [
            file.parent
            for file in reservoir.STUDIES.glob("*/inputs.json")
            if (file.parent / "visuals.json").is_file()
            and reservoir.validate.read_json(file) == state
        ]
        if not folders:
            self.skipTest("Run reservoir.py review to capture this build")
        folder = max(folders)
        entry = reservoir.SAVED / (reservoir.UPROJECT.stem + ".app")
        self.assertTrue(entry.is_symlink())
        self.assertEqual(entry.resolve(), exe.parents[2])
        shots = folder / "shots"
        log = (shots / "run.log").read_text(errors="replace")
        self.assertEqual(log.splitlines()[0], "PROCESS priority=utility nice=14")
        timing = (folder / "play/run.log").read_text(errors="replace")
        self.assertEqual(timing.splitlines()[0], "PROCESS priority=inherited")
        self.assertTrue(reservoir.CLEAN.search(timing))
        visuals = study.visuals(shots, log)
        before, after = visuals["standing_kg_after_hits"]
        self.assertGreater(before, after)
        self.assertGreaterEqual(after, 0)
        for name, value, wrong in (
            ("p.Chaos.Solver.Collision.CullDistance", "1", "3"),
            ("p.Chaos.Collision.MinCullDistanceScale", "0.5", "1"),
            ("p.Chaos.Solver.Sleep.PartialIslandSleep", "false", "true"),
        ):
            with (
                self.subTest(setting=name),
                self.assertRaisesRegex(ValueError, re.escape(name)),
            ):
                study.visuals(
                    shots, log.replace(f'{name} = "{value}"', f'{name} = "{wrong}"')
                )
        for good, bad in (
            ("idle=1", "idle=0"),
            ("releases=4", "releases=3"),
            ("pause=1", "pause=0"),
            ("hud=1", "hud=0"),
            ("resume=1", "resume=0"),
            ("refocus=1", "refocus=0"),
            ("tap=1", "tap=0"),
            ("aim=1", "aim=0"),
            ("drag=1", "drag=0"),
            ("raw=1", "raw=0"),
            ("hold=1", "hold=0"),
            ("menu=1", "menu=0"),
            ("frozen=1", "frozen=0"),
            ("resumed=1", "resumed=0"),
        ):
            with (
                self.subTest(bad=bad),
                self.assertRaisesRegex(ValueError, "mouse release"),
            ):
                study.visuals(shots, log.replace(good, bad))
        self.assertEqual(visuals, reservoir.validate.read_json(folder / "visuals.json"))
        with tempfile.TemporaryDirectory() as tmp:
            frozen = Path(tmp)
            for name in ("pause_menu.png", "pause_clean.png"):
                shutil.copyfile(shots / "pause_menu.png", frozen / name)
            with self.assertRaisesRegex(ValueError, "pause menu did not clear"):
                study.paused_frames(frozen)
            for name in ("wind.png", "shallows.png"):
                shutil.copyfile(shots / "wind.png", frozen / name)
            with self.assertRaisesRegex(ValueError, "still reflections"):
                study.water_motion(frozen)
            for name in ("bridge", "causeway"):
                for suffix in ("", "_later"):
                    shutil.copyfile(
                        shots / f"{name}.png", frozen / f"{name}{suffix}.png"
                    )
                with self.assertRaisesRegex(ValueError, name + " reflection frozen"):
                    study.bridge_motion(frozen, log)
                shutil.copyfile(
                    shots / f"{name}_later.png", frozen / f"{name}_later.png"
                )
            self.assertEqual(
                study.bridge_motion(frozen, log), visuals["water"]["bridge_motion"]
            )
            with self.assertRaisesRegex(ValueError, "invalid bridge water field"):
                study.bridge_motion(
                    frozen, re.sub(r"height_mm=[\d.]+", "height_mm=0", log)
                )
            # A moving foreground can hide a frozen reflection in a whole-lake
            # difference. Replace only the band beneath the three lit piers.
            with (
                Image.open(shots / "bridge.png") as first,
                Image.open(shots / "bridge_later.png") as second,
            ):
                band = (580, 520, 1380, 630)
                second.paste(first.crop(band), band)
                second.save(frozen / "bridge_later.png")
            with self.assertRaisesRegex(ValueError, "rigid pier reflection"):
                study.bridge_motion(frozen, log)
        scene = reservoir.validate.read_json(reservoir.DATA / "scene.json")
        for sun, (x, y, z) in zip(
            visuals["sun"],
            ((0.72, -0.66, 0.225), (0.36, -0.77, 0.53), (0.68, 0.71, 0.18)),
            strict=True,
        ):
            self.assertAlmostEqual(
                sun["azimuth"], math.degrees(math.atan2(y, x)) % 360, delta=0.02
            )
            self.assertAlmostEqual(
                sun["elevation"],
                math.degrees(math.atan2(z, math.hypot(x, y))),
                delta=0.02,
            )
        self.assertGreater(visuals["outcrops"]["blocked_cells"], 100)
        self.assertGreater(visuals["surface"]["bed_contacts"], 0)
        self.assertGreater(visuals["surface"]["gravel"], 0)
        self.assertGreater(visuals["spillway"]["froth_m"], 0)
        self.assertGreater(visuals["spillway"]["openings"], 0)
        self.assertGreater(visuals["spillway"]["airborne_drops"], 0)
        scene = reservoir.validate.read_json(reservoir.DATA / "scene.json")
        jet = next(m for m in scene["models"] if m["role"] == "spill")
        self.assertGreater(
            visuals["spillway"]["liquid"]["triangles"],
            16 * sum(p["indices"] // 3 for p in jet["parts"]),
        )
        self.assertGreater(visuals["rock_support"]["checked"], 0)
        self.assertEqual(
            visuals["concrete_drop"]["sunk"], visuals["concrete_drop"]["pieces"]
        )
        self.assertGreater(min(visuals["damage"].values()), 0)
        data = study.unreal(folder / "play", scene, "play")
        report = reservoir.validate.read_json(folder / "results.json")
        self.assertEqual(report["scale"], 1)
        self.assertEqual(data, report["results"]["play"])
        self.assertEqual(sum(group["n"] for group in data.values()), 600)


if __name__ == "__main__":
    unittest.main()
