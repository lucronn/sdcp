import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from submission_output import audit_file, classify, roster_coverage


def game(name="race", **changes):
    result = dict(
        game_id=name,
        status="ok",
        score=None,
        normalized_score=0.0,
        elapsed_s=6,
        steps=28,
        action_errors=0,
        dropped=0,
        cadence_stats=dict(replies=28, refused=0, dropped=0),
        render_stats=dict(game_s=6, wall_capped_s=None),
    )
    return {**result, **changes}


def coverage(games, registry):
    rows = [dict(game_id=g["game_id"], score=g["normalized_score"]) for g in games]
    details = dict(per_game_results=games)
    return roster_coverage(classify(rows, details), details, registry)


class PublicRosterTest(unittest.TestCase):
    registry = dict(default_minutes=0.1, games={"race": {}, "maze": {"minutes": 0.1}})

    def test_missing_from_both_files_and_unexpected_game(self):
        result = coverage([game(), game("other")], self.registry)
        self.assertFalse(result["complete"])
        self.assertEqual(result["unexpected_games"], ["other"])
        self.assertEqual(result["games"][1]["game_id"], "maze")
        self.assertIn("missing score row", result["games"][1]["problems"])
        self.assertIn("missing game details", result["games"][1]["problems"])

    def test_complete_run_and_game_duration_override(self):
        registry = dict(default_minutes=1, games={"race": {"minutes": 0.1}, "maze": {}})
        maze = game(
            "maze",
            score=0,
            elapsed_s=60,
            render_stats=dict(game_s=60, wall_capped_s=None),
        )
        report = coverage([maze, game()], registry)
        self.assertTrue(report["complete"])
        race, maze = report["games"]
        self.assertEqual(
            (race["scheduled"], race["unanswered"], race["reading"]),
            (29, 1, "unavailable"),
        )
        self.assertEqual((maze["scheduled"], maze["reading"]), (299, "measured"))

    def test_shortened_skipped_and_unclean_receipts(self):
        registry = dict(default_minutes=0.1, games={"race": {}})
        for changes in (
            dict(elapsed_s=5),
            dict(status="skipped: timeout"),
            dict(steps=0, cadence_stats=dict(replies=0, refused=0, dropped=0)),
            dict(steps=29),
            dict(steps=True),
            dict(action_errors=True),
            dict(dropped=1),
            dict(cadence_stats=dict(replies=28, refused=1, dropped=0)),
            dict(render_stats=dict(game_s=6, wall_capped_s=6)),
            dict(render_stats={}),
            dict(wall_capped_s=6),
        ):
            with self.subTest(changes=changes):
                result = coverage([game(**changes)], registry)
                self.assertFalse(result["complete"])
                self.assertTrue(result["games"][0]["problems"])

    def test_file_with_missing_or_failing_participant_log(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            output, registry, log = (
                folder / f
                for f in ("submission.parquet", "games.json", "participant.log")
            )
            pl.DataFrame([{"game_id": "race", "score": 0.0}]).write_parquet(output)
            (folder / "gga_run_details.json").write_text(
                json.dumps(dict(per_game_results=[game()]))
            )
            registry.write_text(
                json.dumps(dict(default_minutes=0.1, games={"race": {}}))
            )
            startup = "[GGA InferenceServer] Loaded agent: Agent\n"
            for lines, loaded, count, clean in (
                ("", 0, 0, False),
                (startup, 1, 0, True),
                (
                    startup
                    + "[GGA InferenceServer] Agent error:\nValueError: example\n",
                    1,
                    1,
                    False,
                ),
                (startup * 2, 2, 0, False),
            ):
                log.write_text(lines)
                report = audit_file(output, registry=registry, participant_log=log)
                self.assertEqual(
                    report["participant"],
                    dict(loaded_agents=loaded, callback_errors=count, clean=clean),
                )
                self.assertEqual(report["complete"], clean)

    def test_invalid_registry_and_malformed_counters(self):
        for registry in (
            {},
            [],
            {"games": {}},
            {"games": {"race": []}},
            {"games": {"race": {"minutes": 0}}},
            {"default_minutes": True, "games": {"race": {}}},
        ):
            with self.subTest(registry=registry), self.assertRaises(ValueError):
                coverage([game()], registry)
        with self.assertRaisesRegex(ValueError, "cadence"):
            coverage([game(cadence_stats=["unknown"])], self.registry)


if __name__ == "__main__":
    unittest.main()
