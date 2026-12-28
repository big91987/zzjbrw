"""Failure and retry checks on the generated streams and real reference captures."""

import json
import math
import re
import shutil
import struct
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "Tools"))
import reservoir
import study


class EngineTests(unittest.TestCase):
    def test_survey_and_prepared_site(self):
        data = reservoir.SURVEY.read_bytes()
        scene = reservoir.validate.read_json(reservoir.DATA / "scene.json")
        self.assertEqual(reservoir.survey_site(reservoir.SURVEY), scene["site"])
        with tempfile.TemporaryDirectory() as temp:
            copy = Path(temp) / "Range.bin"
            for invalid in (data[:17], data[:-1], data[:40] + bytes([data[40] ^ 1]) + data[41:]):
                copy.write_bytes(invalid)
                with self.assertRaisesRegex(ValueError, "survey"):
                    reservoir.survey_site(copy)
            copy.write_bytes(data)
            self.assertEqual(reservoir.survey_site(copy), scene["site"])

    def test_survey_in_cooked_landscape(self):
        app = reservoir.packaged()
        if not app:
            self.skipTest("Bake the current terrain first")
        log = (app.parents[5] / "bake.log").read_text(errors="replace")
        result = re.search(
            r"RESERVOIR_SURVEY boundary=(\d+) range_m=(\d+) max_m=([\d.]+) triangles=(\d+)", log
        )
        self.assertIsNotNone(result)
        cols, rings, edge, radius = struct.unpack_from("<IIff", reservoir.SURVEY.read_bytes(), 4)
        self.assertEqual(cols % int(result[1]), 0)
        self.assertEqual(float(result[2]), radius)
        self.assertGreater(float(result[3]), edge)
        self.assertEqual(int(result[4]), cols * rings * 2)

    def test_incomplete_film_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "frames").mkdir()
            with self.assertRaisesRegex(ValueError, "600 consecutive"):
                reservoir.encode_film(root)
            self.assertFalse((root / "ReservoirNatural.mp4").exists())

    def test_independent_build_directory_and_bundle(self):
        other = ROOT.parent / "unreal"
        self.assertNotEqual(ROOT.resolve(), other.resolve())
        self.assertNotEqual(reservoir.UPROJECT.stem, "Reservoir")
        self.assertEqual(reservoir.SAVED.resolve().parent, ROOT)
        original = other / "Saved/built.json"
        if original.is_file():
            old = original.parent / reservoir.validate.read_json(original)["application"]
            self.assertFalse(reservoir.is_project_app(old))
        this_app = reservoir.packaged()
        if this_app:
            self.assertTrue(reservoir.is_project_app(this_app))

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
                version, {"MajorVersion": major, "MinorVersion": minor, "PatchVersion": 1}
            )
            with self.assertRaisesRegex(ValueError, "install pending"):
                reservoir.find_engine([root], required)
            pending.unlink()
            for location in (root, engine):
                self.assertEqual(
                    reservoir.find_engine([location], required), (engine.resolve(), f"{required}.1")
                )

    def test_engine_version_must_match_the_project(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            file = root / "Engine/Build/Build.version"
            file.parent.mkdir(parents=True)
            reservoir.dump(file, {"MajorVersion": 5, "MinorVersion": 8, "PatchVersion": 0})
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
            shutil.copyfile(reservoir.ART / "materials.json", p / "missing" / "materials.json")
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
        self.assertIn("Materials/M_Needles.uasset", inventory)
        for species in ("Needles", "Leaves"):
            for variant in range(3):
                self.assertIn(f"Meshes/SM_{species}Shoot_{variant}.uasset", inventory)
        self.assertFalse(any("fir_alpha" in path or "apple_alpha" in path for path in inventory))
        self.assertIn("Textures/T_Aerosol.uasset", inventory)
        for atlas in ("WaterWaveN", "WaterNoise", "BlastVolume"):
            self.assertNotIn(f"Textures/T_{atlas}.uasset", inventory)
        for obsolete in ("Glow", "TargetTriplanar", "BlastCloud", "MuzzleStar", "CraterDecal"):
            self.assertNotIn(f"Materials/M_{obsolete}.uasset", inventory)
        self.assertEqual(len(inventory), len({p.casefold() for p in inventory}))
        catalog = reservoir.validate.read_json(reservoir.ART / "materials.json")
        for kind in {m["type"] for m in catalog.values()}:
            self.assertTrue((ROOT / "Shaders" / (kind + ".hlsl")).is_file(), kind)

    def test_finish_and_texture_import(self):
        catalog = reservoir.validate.read_json(reservoir.ART / "materials.json")
        roles = {"srgb": set(), "normals": set(), "masks": set(), "hdr": set()}
        for spec in catalog.values():
            if spec.get("painted"):
                self.assertEqual(spec["metal"], 0)
            for slot, name in spec["textures"].items():
                if slot == "Panorama":
                    channel = "hdr"
                elif slot in ("ARM", "Rough", "Grain", "Cutout"):
                    channel = "masks"
                elif slot in ("NormalMap", "Fissure") or slot.endswith("N"):
                    channel = "normals"
                else:
                    channel = "srgb"
                roles[channel].add(name)
        self.assertEqual(len(set().union(*roles.values())), sum(map(len, roles.values())))
        self.assertTrue(any("_metal" in path for path in roles["srgb"]))
        self.assertTrue(any(spec.get("painted") for spec in catalog.values()))
        self.assertFalse(any("concrete_panels/" in path for path in roles["srgb"]))
        app = reservoir.packaged()
        if not app:
            self.skipTest("Bake the current project to check UE's imported channels")
        log = (app.parents[5] / "bake.log").read_text(errors="replace")
        bases = re.findall(
            r"RESERVOIR_NORMALS mesh=(\w+) vertices=(\d+) invalid=(\d+) uv=([01])", log
        )
        scene = reservoir.validate.read_json(reservoir.DATA / "scene.json")
        inventory, _ = reservoir.art_inventory(scene)
        expected = [Path(f).stem.removeprefix("SM_") for f in inventory if f.startswith("Meshes/")]
        self.assertCountEqual([row[0] for row in bases], expected)
        self.assertEqual({item[3] for item in bases}, {"0", "1"})
        self.assertEqual([name for name, n, bad, _ in bases if not int(n) or int(bad)], [])
        counts = " ".join(f"{k}={len(v)}" for k, v in roles.items())
        self.assertTrue("RESERVOIR_TEXTURES " + counts in log, counts)
        cuts = dict(re.findall(r"RESERVOIR_CONCRETE (\w+) inset_vertices=(\d+)", log))
        structures = scene["models"]
        self.assertEqual(
            set(cuts), {m["id"] for m in structures if any("lift" in s for s in m["parts"])}
        )
        self.assertTrue(any(int(n) > 0 for n in cuts.values()))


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
    def play_log(self, supported=1):
        return (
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
            'r.ScreenPercentage = "75"\n'
        )

    def test_gpu_report_needs_all_inclusive_samples(self):
        def block(i):
            return f"GPU Profile for Frame {i} - Graphics pipeline 0 - GPU 0\n0.000 ms ┃ 34.251 ms ┃ <root>\n"

        partial = "".join(block(i) for i in range(1, 5))
        for log in (partial, partial + block(4), partial + block(5).replace("34.251", "0.000")):
            with self.assertRaises(ValueError):
                study.graphics_frames(log)
        self.assertEqual(study.graphics_frames(partial + block(5))[-1], {"frame": 5, "gpu": 34.251})

    def test_planar_render_or_disabled_water_is_rejected(self):
        settings = self.play_log()
        self.assertTrue(study.check_play_settings(settings))
        with self.assertRaisesRegex(ValueError, "planar capture"):
            study.check_play_settings(
                settings + "Running UpdatePlanarReflectionContents_RenderThread."
            )
        with self.assertRaisesRegex(ValueError, "SingleLayer.Reflection"):
            study.check_play_settings(settings.replace('Reflection = "1"', 'Reflection = "0"'))
        with self.assertRaisesRegex(ValueError, "ScreenPercentage"):
            study.check_play_settings(settings.replace('"75"', '"100"'))
        with self.assertRaisesRegex(ValueError, "VSMFiltering"):
            study.check_play_settings(settings.replace('VSMFiltering = "1"', 'VSMFiltering = "0"'))

    def test_hardware_and_software_fallback_recover(self):
        for supported in (0, 1):
            settings = self.play_log(supported)
            self.assertEqual(study.check_play_settings(settings), bool(supported))
            settings += f"RESERVOIR_HWRT supported={supported} requested=0 enabled=0\n"
            with self.assertRaisesRegex(ValueError, "recovery"):
                study.check_play_settings(settings, switches=True)
            settings += f"RESERVOIR_HWRT supported={supported} requested=1 enabled={supported}\n"
            self.assertEqual(study.check_play_settings(settings, switches=True), bool(supported))

    def test_ray_tracing_capability_alone_does_not_prove_lumen_is_enabled(self):
        log = self.play_log()
        with self.assertRaisesRegex(ValueError, "HardwareRayTracing"):
            study.check_play_settings(
                log.replace('HardwareRayTracing = "1"', 'HardwareRayTracing = "0"')
            )
        with self.assertRaisesRegex(ValueError, "LightingMode"):
            study.check_play_settings(log.replace('LightingMode = "1"', 'LightingMode = "0"'))
        with self.assertRaisesRegex(ValueError, "selection"):
            study.check_play_settings(log.replace("enabled=1", "enabled=0"))

    def test_current_play_review(self):
        exe = reservoir.packaged()
        if not exe:
            self.skipTest("Build the current Mac application first")
        state = reservoir.validate.read_json(reservoir.SAVED / "built.json")
        folders = [
            file.parent
            for file in reservoir.STUDIES.glob("*/inputs.json")
            if reservoir.validate.read_json(file) == state
        ]
        if not folders:
            self.skipTest("Run reservoir.py review to capture this build")
        folder = max(folders)
        entry = reservoir.SAVED / (reservoir.UPROJECT.stem + ".app")
        self.assertTrue(entry.is_symlink())
        self.assertEqual(entry.resolve(), exe.parents[2])
        shots = folder / "shots"
        visuals = study.visuals(shots, (shots / "run.log").read_text(errors="replace"))
        self.assertEqual(visuals, reservoir.validate.read_json(folder / "visuals.json"))
        scene = reservoir.validate.read_json(reservoir.DATA / "scene.json")
        latitude = math.radians(scene["site"]["latitude"])
        for sun in visuals["sun"]:
            angle = math.radians(15 * (sun["solar_hours"] - 12))
            self.assertAlmostEqual(
                math.sin(math.radians(sun["elevation"])),
                math.cos(latitude) * math.cos(angle),
                delta=0.0001,
            )
        data = study.unreal(folder / "play", scene, "play")
        self.assertEqual(
            data, reservoir.validate.read_json(folder / "results.json")["results"]["play"]
        )
        self.assertEqual(sum(group["n"] for group in data.values()), 600)


if __name__ == "__main__":
    unittest.main()
