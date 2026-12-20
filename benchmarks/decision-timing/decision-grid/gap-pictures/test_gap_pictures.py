"""Check scarce budgets, invalid cadence, and shared stores without writing partial pairs."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from practice_gap_pictures import GapPictures


def row(frame, cadence=4):
    return dict(frame=frame, grid_frames=cadence, fps=20, tool="skip", previous=None)


class GapPictureTests(unittest.TestCase):
    def test_never_records_uncertain_alignment_or_a_contiguous_delivery(self):
        with TemporaryDirectory() as tmp:
            store = GapPictures(Path(tmp) / "images",10)
            for issued, following in ((row(8),row(12)),(row(8),row(17)),(row(16),row(8)),
                                      (row(8),row(20,5)),(row(8,0),row(20,0))):
                store.observe((issued,b"first"),following,b"later")
                self.assertNotIn("gap_pictures",following)
            self.assertFalse(store.folder.exists())

    def test_identical_bytes_cost_once_even_across_overlapping_writers(self):
        with TemporaryDirectory() as tmp:
            store = GapPictures(Path(tmp) / "images",4)
            def reported(_):
                after = row(16)
                store.observe((row(8),b"same"),after,b"same")
                return after["gap_pictures"]["stored"]
            with ThreadPoolExecutor(max_workers=4) as pool:
                self.assertEqual(list(pool.map(reported, range(8))), [True]*8)
            self.assertEqual(store.used,4)
            self.assertEqual(store.saved_pairs,8)
            self.assertEqual(len(list(store.folder.iterdir())),1)

    def test_second_write_failure_removes_only_the_new_first_file(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            protected = folder / (sha256(b"second").hexdigest()+".jpg")
            protected.write_bytes(b"existing file")
            store = GapPictures(folder,30)
            after = row(16)
            with self.assertRaises(FileExistsError):
                store.observe((row(8),b"first"),after,b"second")
            self.assertEqual(list(folder.iterdir()),[protected])
            self.assertEqual(protected.read_bytes(),b"existing file")
            self.assertEqual(store.used,0)
            self.assertEqual(store.saved_pairs,0)
            self.assertNotIn("gap_pictures",after)


if __name__ == "__main__":
    unittest.main()
