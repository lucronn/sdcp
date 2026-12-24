"""Specific regressions for bounded writing and byte-identical camera restoration."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory
import unittest

from pack import pack, unpack

HERE = Path(__file__).resolve().parent
PictureRecorder = runpy.run_path(str(HERE.parent/'play.py'))['PictureRecorder']
SOURCE = HERE.parents[1]/'moving-lanes/transfer/decision-clock/release-ending.jpg'


def packet(frame, data):
    return dict(frame=frame, elapsed_s=frame/20, frames=[(frame/20,data)], image=data,
                held={}, info={'width':920})


class CameraStorage(unittest.TestCase):
    def test_write_failure_reaches_the_producer_and_withholds_manifest(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            sink = PictureRecorder(root)
            sink.directory.rmdir()
            for i in range(2):
                sink.observe(packet(i,bytes([i])))
            with self.assertRaises(FileNotFoundError):
                sink.observe(packet(2,b'third'))
            with self.assertRaises(FileNotFoundError):
                sink.finish()
            self.assertFalse((root/'pictures.json').exists())

    def test_duplicates_keep_both_times_and_one_original_file(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            sink = PictureRecorder(root)
            data = bytearray(b'original')
            sink.observe(packet(4,data))
            data[0] = ord('x')
            sink.observe(packet(8,b'original'))
            self.assertFalse((root/'pictures.json').exists())
            sink.finish()
            files = list((root/'pictures').iterdir())
            self.assertEqual([p.read_bytes() for p in files], [b'original'])
            rows = json.loads((root/'pictures.json').read_bytes())
            self.assertEqual([row['frame'] for row in rows],[4,8])
            self.assertIsNone(rows[1]['info'])
            self.assertEqual(rows[0]['image'],rows[1]['image'])

    def test_mixed_camera_recovers_original_bytes_and_existing_destinations(self):
        a = SOURCE.read_bytes()
        b = a + b'retained extra bytes after end of JPEG'
        with TemporaryDirectory() as temp:
            root = Path(temp)
            game = root/'trial'
            game.mkdir()
            sink = PictureRecorder(game)
            for i,data in enumerate((a,b)):
                sink.observe(packet(i,data))
            sink.finish()
            (game/'turns.jsonl').write_bytes(b'receipt\n')
            archive = root/'game.camera.tar.zst'
            result = pack(game,archive,restart=True)
            self.assertEqual((result['restart_encoded'],result['pictures']),(1,2))
            target = root/'rebuilt'
            unpack(archive,target)
            rebuilt = target/'cameras/trial'
            for source in game.rglob('*'):
                if source.is_file():
                    self.assertEqual(source.read_bytes(),(rebuilt/source.relative_to(game)).read_bytes())
            with self.assertRaises(FileExistsError):
                unpack(archive,target)
            with self.assertRaises(FileExistsError):
                pack(game,archive,restart=True)
            damaged = root/'cut.zst'
            damaged.write_bytes(archive.read_bytes()[:100])
            with self.assertRaises(Exception):
                unpack(damaged,root/'partial')
            self.assertFalse((root/'partial').exists())


if __name__ == '__main__':
    unittest.main()
