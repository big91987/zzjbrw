"""Failure and retry checks on the generated streams and real reference captures."""

import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "Tools"))
import reservoir
import study


class EngineTests(unittest.TestCase):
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
        self.assertEqual(len(inventory), len({p.casefold() for p in inventory}))
        catalog = reservoir.validate.read_json(reservoir.ART / "materials.json")
        for kind in {m["type"] for m in catalog.values()}:
            self.assertTrue((ROOT / "Shaders" / (kind + ".hlsl")).is_file(), kind)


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


if __name__ == "__main__":
    unittest.main()
