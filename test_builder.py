"""Offline builder checks. No game files or host binaries needed."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import io
import zipfile

import audit_leaves
import check_source
import jetpack
import playground


class SafetyTests(TestCase):
    def test_source_guard(self):
        self.assertRaises(ValueError, check_source.check, "README.md", b"bad\0")
        self.assertRaises(ValueError, check_source.check, "test.exe", b"not an executable")
        self.assertRaises(ValueError, check_source.check, "README.md", b"x" * 1024)

    def test_leaf_audit_dependency_graph(self):
        modules = {"base": [], "addon": ["base"], "missing": ["absent"],
                   "cycle_a": ["cycle_b"], "cycle_b": ["cycle_a"]}
        self.assertEqual(audit_leaves.resolve_dependencies(modules), {"base", "addon"})

    def test_leaf_audit_duplicate_and_disabled(self):
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            for name in ("first.leaf", "second.leaf", "old.leaf.disabled"):
                (directory / name).touch()
            with patch.object(audit_leaves, "read_leaf", return_value=("same", [], "", b"")):
                count, ready, issues = audit_leaves.audit(directory)
            self.assertEqual(count, 2)
            self.assertEqual(ready, set())
            self.assertIn("duplicate manifest ID", issues[0][1])

    def test_leaf_audit_bad_archive_is_reported(self):
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            (directory / "broken.leaf").write_bytes(b"not a ZIP")
            count, ready, issues = audit_leaves.audit(directory)
            self.assertEqual((count, ready), (1, set()))
            self.assertEqual(issues[0][0], "broken.leaf")

    def test_no_path_escape(self):
        for bad in ["../x", "/bad", "odd//x", "a./file", "C:bad", "a\\x", "a/../x"]:
            with self.subTest(bad=bad):
                self.assertRaises(ValueError, playground.member_ok, bad)

    def test_bogus_inputs(self):
        self.assertRaises(ValueError, playground.verify_pe, b"plain text")
        self.assertRaises(ValueError, jetpack.idle_clip, b"unrecognized")
        for item in ("../a", "missing.dll"):
            data = io.BytesIO()
            with zipfile.ZipFile(data, "w") as z:
                z.writestr(item, "wrong")
            self.assertRaises(ValueError, playground.read_leaf, data)

    def test_invalid_host(self):
        data = io.BytesIO()
        with zipfile.ZipFile(data, "w") as z:
            z.writestr("leaf.ini", "format=1\nid=player\nname=TV\nabi=1\n"
                       "architecture=x86_64\nentry=leaf_player.dll\nhost_build=wrong\n")
            z.writestr("leaf_player.dll", "dummy")
        self.assertRaisesRegex(ValueError, "Incompatible", playground.read_leaf, data)

    def test_staging_rollback(self):
        with TemporaryDirectory() as temp:
            base = Path(temp)
            out = base / "profile"
            source = base / "input.txt"
            source.write_bytes(b"keep")
            with patch.object(playground.shutil, "copyfile", side_effect=OSError("simulated")):
                self.assertRaises(OSError, playground.publish, out,
                                  {"engine/Leafie.exe": b"test", "data.txt": source})
            self.assertEqual(list(base.iterdir()), [source])
            self.assertEqual(source.read_bytes(), b"keep")

    def test_no_clobber(self):
        with TemporaryDirectory() as temp:
            out = Path(temp)
            marker = out / "save"
            marker.write_bytes(b"keep")
            self.assertRaises(ValueError, playground.publish, out, {"engine/Leafie.exe": b"test"})
            self.assertEqual(marker.read_bytes(), b"keep")

    def test_preflight_does_not_overwrite_source_or_workspace(self):
        from argparse import Namespace
        import build_local
        with TemporaryDirectory() as temp:
            base = Path(temp)
            source = base / "source"
            source.mkdir()
            opts = Namespace(source=str(source), librw=str(source), ucrt=str(source), vc=str(source),
                             sa=None, work=str(source / "build"), out=str(base / "out"))
            self.assertRaisesRegex(ValueError, "outside all inputs", build_local.prepare, opts)
            opts.work = opts.out
            self.assertRaisesRegex(ValueError, "outside all inputs", build_local.prepare, opts)
            opts.work = str(base / "build")
            self.assertRaisesRegex(ValueError, "Incomplete Playground", build_local.prepare, opts)
            self.assertEqual(list(base.iterdir()), [source])

    def test_compiler_error_is_not_a_release(self):
        from argparse import Namespace
        import subprocess
        import build_local
        with TemporaryDirectory() as temp:
            base = Path(temp)
            work = base / "build"
            out = base / "out"
            args = (base, base, base, work, out, "cmake", "ninja")
            with patch.object(build_local, "prepare", return_value=args), patch.object(
                    build_local.subprocess, "run", side_effect=subprocess.CalledProcessError(1, "cmake")):
                self.assertRaises(subprocess.CalledProcessError, build_local.build,
                                  Namespace(dry_run=False, jobs=1))
            self.assertFalse(out.exists())

    def test_traversal_mesh_and_index_bounds(self):
        import traversal
        from struct import pack
        self.assertRaises(ValueError, list, traversal.blocks(pack("<III", 16, 200, 1)))
        self.assertRaises(ValueError, list, traversal.blocks(b"truncated"))
        self.assertRaises(ValueError, traversal.child, pack("<III", 7, 0, 1) * 2, 7)
        with TemporaryDirectory() as temp:
            base = Path(temp)
            (base / "models").mkdir()
            directory = base / "models/gta3.dir"
            directory.write_bytes(pack("<II24s", 1, 1, b"ap_hotelpool.dff"))
            self.assertRaisesRegex(ValueError, "missing", traversal.pools, base)
            directory.write_bytes(directory.read_bytes() * 2)
            self.assertRaisesRegex(ValueError, "Duplicate", traversal.pools, base)

    def test_only_horizontal_water_surfaces(self):
        import traversal
        self.assertTrue(traversal.horizontal([(0,0,0), (1,0,0), (0,1,0)]))
        self.assertFalse(traversal.horizontal([(0,0,0), (1,0,0), (0,0,1)]))
        self.assertFalse(traversal.horizontal([(0,0,0)] * 3))

    def test_movement_bank_rejects_duplicate_and_out_of_bounds(self):
        import traversal
        from struct import pack
        row = pack("<IHH24s", 1, 1, 0, b"swim.ifp")
        with TemporaryDirectory() as temp:
            archive = Path(temp) / "animations.img"
            archive.write_bytes(pack("<4sI", b"VER2", 2) + row * 2)
            self.assertRaisesRegex(ValueError, "duplicate", traversal.swim_bank, archive)
            archive.write_bytes(pack("<4sI", b"VER2", 1) + row)
            self.assertRaisesRegex(ValueError, "Truncated", traversal.swim_bank, archive)
            self.assertRaises(ValueError, jetpack.clips, pack("<4sI28x", b"ANP3", 28),
                              traversal.CLIMBS)

    def test_inventory_matches_recipes(self):
        rows = [line.strip("|").split("|") for line in Path(__file__).with_name(
            "MODULES.md").read_text(encoding="utf-8").splitlines() if ".dll |" in line]
        modules = {row[0].strip() for row in rows}
        self.assertEqual(len(rows), 28)
        self.assertEqual(len(modules), 28)
        self.assertEqual({r[0].strip() for r in rows if r[-1].strip() == "Build"},
                         set(playground.MODULES))
        for row in rows:
            self.assertTrue(set(row[-2].strip().split(",")) <= modules | {"-"})
