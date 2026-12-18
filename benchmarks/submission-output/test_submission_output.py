import json
from pathlib import Path
import tempfile
import unittest

import polars as pl

from submission_output import audit_file, classify


def row(score=0.0, game_id='off_line'):
    return {'game_id': game_id, 'score': score}


def details(**kwargs):
    return {'per_game_results': [dict({'game_id': 'off_line', 'normalized_score': 0.0,
                                       'score': 0.0, 'status': 'ok'}, **kwargs)]}


class SubmissionOutputTest(unittest.TestCase):
    def test_score_contract(self):
        cases = [(0, 0, 'measured'), (None, 0, 'unavailable'), (float('nan'), 0, 'unavailable'),
                 (.3, .3, 'measured'), (-2, 0, 'measured'), (2, 1, 'measured'),
                 (float('inf'), 1, 'unverified'), (-float('inf'), 0, 'unverified')]
        for raw, score, reading in cases:
            with self.subTest(raw=raw):
                got = classify([row(score)], details(score=raw, normalized_score=score))
                self.assertEqual(got['rows'][0]['reading'], reading)

    def test_missing_provenance_and_failed_episode(self):
        for without in ('score', 'status'):
            receipt = details()
            del receipt['per_game_results'][0][without]
            self.assertEqual(classify([row()], receipt)['rows'][0]['reading'], 'unverified')
        self.assertEqual(classify([row()])['rows'][0]['reading'], 'unverified')
        for fields in ({'status': 'skipped: time'}, {'agent_error': 'timeout'}, {'crashed_twice': True}):
            self.assertEqual(classify([row()], details(**fields))['rows'][0]['reading'], 'incomplete')

    def test_reject_conflicting_rows(self):
        p = row(game_id='placeholder')
        cases = [([p, row()], None), ([p], details()), ([row(1, 'placeholder')], None),
                 ([row(), row()], None), ([row()], {'per_game_results': [details()['per_game_results'][0]] * 2}),
                 ([row()], details(game_id='other')), ([row()], details(normalized_score=True)),
                 ([row(.5)], details()), ([row()], details(score=.5)), ([row()], details(score='0')),
                 ([row()], dict(details(), per_game_scores={'off_line': .25})),
                 ([row()], dict(details(), per_game_scores={'other': 0})),
                 ([row(True)], None), ([row(-.1)], None), ([row(None)], None), ([row(float('nan'))], None),
                 ([row(float('inf'))], None), ([], None), ([{'score': 0}], None), ([dict(row(), extra=1)], None)]
        for rows, receipt in cases:
            with self.subTest(rows=rows, receipt=receipt), self.assertRaises(ValueError):
                classify(rows, receipt)

    def test_read_only_and_sibling(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'submission.parquet'
            pl.DataFrame([row(game_id='placeholder')]).write_parquet(path)
            self.assertEqual(audit_file(path)['kind'], 'save_placeholder')
            pl.DataFrame([row()]).write_parquet(path)
            original = path.read_bytes()
            sibling = path.with_name('gga_run_details.json')
            sibling.write_text(json.dumps(details(score=None)))
            self.assertEqual(audit_file(path)['rows'][0]['reading'], 'unavailable')
            sibling.write_text('null')
            with self.assertRaises(ValueError):
                audit_file(path)
            self.assertEqual(original, path.read_bytes())


if __name__ == '__main__':
    unittest.main()
