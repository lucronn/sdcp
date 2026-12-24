from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import practice_replay as replay


class ReplayTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.native = dict(game_id='maze', status='ok', steps=1, render_stats={'input_timeouts': 0})
        self.write('gga_run_details.json', {'per_game_results': [self.native]})
        (self.root / 'requests.zst').write_bytes(b'recorded stream')
        (self.root / 'turns.jsonl').write_text('{}\n')
        self.receipt = dict(game='maze', evidence_directory='.', steps=1, notebook_sha256='source', agent_errors=0,
                            request_recording=replay.recording_receipt(self.root, ['maze'], 1))
        self.write('practice.json', self.receipt)

    def write(self, name, value):
        (self.root / name).write_text(json.dumps(value))

    def test_file_identity_changes_and_ordinary_or_partial_runs(self):
        self.assertEqual(replay.episodes(self.root)[0], 'source')
        (self.root / 'requests.zst').write_bytes(b'truncated')
        with self.assertRaisesRegex(ValueError, 'identity'):
            replay.episodes(self.root)
        del self.receipt['request_recording']
        self.write('practice.json', self.receipt)
        with self.assertRaisesRegex(ValueError, 'Missing'):
            replay.episodes(self.root)

    def test_circuit_child_retry_and_gateway_timeout(self):
        self.receipt['request_recording']['games'].append('racing')
        self.write('practice.json', self.receipt)
        with self.assertRaisesRegex(ValueError, 'inconsistent'):
            replay.episodes(self.root)
        self.receipt['request_recording']['games'].pop()
        self.write('practice.json', self.receipt)
        (self.root / 'retry').mkdir()
        with self.assertRaisesRegex(ValueError, 'Retry'):
            replay.episodes(self.root)
        (self.root / 'retry').rmdir()
        self.native['render_stats']['input_timeouts'] = 1
        self.write('gga_run_details.json', {'per_game_results': [self.native]})
        with self.assertRaisesRegex(ValueError, 'incomplete'):
            replay.episodes(self.root)

    def test_both_zstandard_writers_preserve_original_bytes(self):
        import pyarrow as pa
        import shutil
        original = (bytes(range(256)) * 6000) + b'final picture'
        for index, encoder in enumerate((None, shutil.which('zstd'))):
            folder = self.root / f'encoder-{index}'
            folder.mkdir()
            with patch.object(replay.shutil, 'which', return_value=encoder):
                with replay.request_stream(folder) as stream:
                    stream.write(original[:1000000])
                    stream.write(original[1000000:])
            with pa.input_stream(str(folder / 'requests.zst'), compression='zstd') as saved:
                self.assertEqual(saved.read(), original)

    def test_nothing_is_sent_after_the_first_difference(self):
        source = dict(tool='skip', params={})
        other = dict(tool='click', params={'x': 1, 'y': 3})
        photo = b'source pixels'
        frames = [4, 8, 12]
        def items(*_):
            for frame in frames:
                yield frame, dict(**source, frame=frame, image_sha256=sha256(photo).hexdigest(),
                                  recorded_request={'sha256': str(frame)}), photo
        received = []
        def send(frame):
            received.append(frame)
            return source if frame == 4 else other
        output = self.root / 'comparison'
        output.mkdir()
        report = {'matched_prefix': 0}
        with patch.object(replay, 'turns', items):
            replay.compare([({'game': 'maze'}, self.root)], send, output, report)
        self.assertEqual(received, [4, 8])
        self.assertEqual(report['matched_prefix'], 1)
        self.assertEqual(report['status'], 'different_action')
        self.assertEqual((output / 'difference.jpg').read_bytes(), photo)
