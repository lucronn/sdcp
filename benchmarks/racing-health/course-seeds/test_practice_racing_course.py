from pathlib import Path
from tempfile import TemporaryDirectory
import json
import unittest

from practice_racing_course import ENTRY, racing_course
from practice_references import game_reference


class PracticeRacingCourseTests(unittest.TestCase):
    def test_default_uses_original_dataset(self):
        with racing_course(Path('original'), 'all', None) as (path, layout):
            self.assertEqual(path, Path('original'))
            self.assertIsNone(layout)

    def test_rejects_invalid_seed_or_absent_race(self):
        for game, seed in [('off_line', -1), ('all', 2**32), ('off_line', True), ('cavebots', 0)]:
            with self.subTest(game=game, seed=seed), self.assertRaises(ValueError):
                with racing_course(Path('unused'), game, seed):
                    self.fail('Invalid course staged')

    def test_new_source_requires_support(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            script = root / 'assets' / ENTRY.parent / 'js/script.js'
            script.parent.mkdir(parents=True)
            script.write_bytes(b'new game source')
            (root / 'games.json').write_text(json.dumps({'games': {'off_line': {'entry': ENTRY.as_posix()}}}))
            with self.assertRaisesRegex(ValueError, 'Unsupported public Off Line'):
                with racing_course(root, 'off_line', 2**32 - 1):
                    self.fail('Unknown source staged')
            self.assertEqual(script.read_bytes(), b'new game source')

    def test_saved_course_never_uses_stock_reference(self):
        receipt = dict(game='off_line', racing={'best_visible': 135}, practice_racing_layout={'seed': 0})
        reference = game_reference(receipt, {'off_line': {'scoring': {'metric': 'score', 'direction': 'maximize', 'reference': 781}}}, None)
        result = reference['comparisons']['observed']
        self.assertIsNone(result['normalized'])
        self.assertEqual(result['unavailable'], 'custom_racing_course')
