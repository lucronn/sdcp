import os
from pathlib import Path
from random import Random
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "pictured-landings/qualification"))
from camera_delta import compact, identity, materialize


class PairedCameras(unittest.TestCase):
    def setUp(self):
        area = TemporaryDirectory()
        self.addCleanup(area.cleanup)
        self.root = Path(area.name)
        self.pack = self.root / "release"
        self.pack.mkdir()
        self.parent = self.root / "parent-decisions.zst"
        self.trial = self.root / "trial-decisions.zst"
        shared = os.urandom(192 * 1024)
        self.parent.write_bytes(shared + os.urandom(16 * 1024))
        self.trial.write_bytes(shared + os.urandom(16 * 1024))
        (self.pack / "parent.zst").hardlink_to(self.parent)
        (self.pack / "trial.zst").hardlink_to(self.trial)
        self.manifest = dict(sources={"parent-decisions.zst":"parent.zst", "trial-decisions.zst":"trial.zst"},
                             files={"parent.zst":identity(self.parent), "trial.zst":identity(self.trial)})

    def make_patch(self):
        compact(self.root, self.pack, self.manifest)
        virtual = self.manifest["virtual"]["trial.zst"]
        return virtual, self.pack / virtual["patch"]

    def test_exact_round_trip_repair_and_cache_hit(self):
        virtual, delta = self.make_patch()
        self.assertLess(delta.stat().st_size, self.trial.stat().st_size)
        self.assertFalse((self.pack / "trial.zst").exists())
        target = self.root / "recovered.zst"
        target.write_bytes(b"stale partial file")
        materialize(target, virtual, self.parent, delta, self.manifest["files"])
        self.assertEqual(target.read_bytes(), self.trial.read_bytes())
        stamp = target.stat().st_mtime_ns
        materialize(target, virtual, self.parent, delta, self.manifest["files"])
        self.assertEqual(stamp, target.stat().st_mtime_ns)

    def test_reject_bad_inputs_without_replacing_output(self):
        virtual, delta = self.make_patch()
        target = self.root / "cached.zst"
        target.write_bytes(self.trial.read_bytes())
        expected = target.read_bytes()
        stamp = target.stat().st_mtime_ns
        wrong_ref = self.root / "wrong.zst"
        wrong_ref.write_bytes(self.parent.read_bytes()[::-1])
        with self.assertRaises(ValueError):
            materialize(target, virtual, wrong_ref, delta, self.manifest["files"])
        delta.write_bytes(delta.read_bytes()[:-1])
        with self.assertRaises(ValueError):
            materialize(target, virtual, self.parent, delta, self.manifest["files"])
        self.assertEqual(target.read_bytes(), expected)
        self.assertEqual(target.stat().st_mtime_ns, stamp)

    def test_wrong_output_pin_cannot_publish(self):
        virtual, delta = self.make_patch()
        target = self.root / "cached.zst"
        target.write_bytes(b"prior")
        for replacement in ({"bytes": 3}, {"sha256": "0" * 64}):
            with self.assertRaises(ValueError):
                materialize(target, {**virtual, **replacement}, self.parent, delta, self.manifest["files"])
            self.assertEqual(target.read_bytes(), b"prior")

    def test_incomplete_delta_never_publishes_partial_bytes(self):
        virtual, delta = self.make_patch()
        delta.write_bytes(delta.read_bytes()[:-8])
        self.manifest["files"][virtual["patch"]] = identity(delta)
        target = self.root / "cached.zst"
        target.write_bytes(b"verified earlier content")
        before = set(self.root.iterdir())
        with self.assertRaises(ValueError):
            materialize(target, virtual, self.parent, delta, self.manifest["files"])
        self.assertEqual(set(self.root.iterdir()), before)
        self.assertEqual(target.read_bytes(), b"verified earlier content")

    def test_unrelated_and_identical_cameras_keep_their_full_member(self):
        self.trial.write_bytes(os.urandom(self.trial.stat().st_size))
        self.manifest["files"]["trial.zst"] = identity(self.trial)
        compact(self.root, self.pack, self.manifest)
        self.assertNotIn("virtual", self.manifest)
        self.assertTrue((self.pack / "trial.zst").is_file())
        self.manifest["sources"]["trial-decisions.zst"] = "parent.zst"
        compact(self.root, self.pack, self.manifest)
        self.assertNotIn("virtual", self.manifest)

    def test_small_difference_keeps_the_smaller_complete_archive(self):
        rng = Random(307)
        reference = rng.randbytes(1024)
        self.parent.write_bytes(reference)
        self.trial.write_bytes(reference[:64] + rng.randbytes(1024)[64:])
        self.manifest["files"] = {"parent.zst": identity(self.parent), "trial.zst": identity(self.trial)}
        patch = subprocess.check_output(["zstd", "-q", "-3", "-T1", "--patch-from=" + str(self.parent), "-c", self.trial])
        self.assertLess(len(patch), self.trial.stat().st_size)
        compact(self.root, self.pack, self.manifest)
        self.assertNotIn("virtual", self.manifest)
        self.assertTrue((self.pack / "trial.zst").is_file())


if __name__ == "__main__":
    unittest.main()
