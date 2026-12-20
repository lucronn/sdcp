import asyncio
import gzip
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from practice_render_clock import callback_overlap, profile_games


class Browser:
    def __init__(self):
        self.episode_frame = 0

    async def _frame_eval(self):
        return self.episode_frame + 1

    async def _shots_after(self):
        return b"picture"

    async def _run_pictured_frame(self):
        self.episode_frame = await self._frame_eval()
        await self._shots_after()
        return self.episode_frame


class Game:
    def __init__(self, game_id):
        self._browser = Browser()


class Gateway:
    _Game = Game

    def _run_single_game(self, game_id, *, failed=False):
        self.last = self._Game(game_id)._browser
        if failed:
            async def failed_picture():
                raise RuntimeError("picture stopped")
            self.last._shots_after = failed_picture
        return asyncio.run(self.last._run_pictured_frame())


class RenderClockTest(unittest.TestCase):
    def test_separate_attempt_files_and_instance_methods_restored(self):
        gateway = Gateway()
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            with profile_games(gateway, root) as reports:
                with self.assertRaisesRegex(RuntimeError, "picture stopped"):
                    gateway._run_single_game("maze", failed=True)
                first = reports["maze"]
                self.assertEqual((first["frame_calls"], first["unfinished_frame_calls"]), (1, 1))
                self.assertEqual(gateway._run_single_game("maze"), 1)
                last = reports["maze"]
                self.assertEqual(last["attempt"], 2)
                self.assertEqual(last["unfinished_frame_calls"], 0)
                self.assertGreaterEqual(last["frame_ns"], last["tick_ns"] + last["picture_wait_ns"])
                self.assertTrue((root / first["file"]).exists())
                with gzip.open(root / last["file"], "rt") as recorded:
                    row = json.loads(recorded.readline())
                self.assertEqual((row["before"], row["after"], row["completed"]), (0, 1, True))
                self.assertNotIn("_run_pictured_frame", vars(gateway.last))
            self.assertNotIn("_run_single_game", vars(gateway))
            self.assertNotIn("_Game", vars(gateway))

    def test_callback_time_only_intersects_existing_frame_intervals(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            report = {"file": "frames.gz"}
            with gzip.open(root / report["file"], "wt") as output:
                for a, b in [(10, 20), (30, 40), (45, 49)]:
                    output.write(json.dumps(dict(start_ns=a, end_ns=b)) + "\n")
            turns = root / "turns.jsonl"
            turns.write_text("".join(json.dumps({"agent_clock": dict(start_ns=a, end_ns=b)}) + "\n"
                                    for a, b in [(0, 10), (11, 13), (17, 31), (32, 46), (49, 55)]))
            self.assertEqual(callback_overlap(report, root, turns),
                             dict(callbacks=5, callback_ns=46, callback_during_frames_ns=15))
            turns.write_text("")
            self.assertEqual(callback_overlap(report, root, turns)["callback_during_frames_ns"], 0)


if __name__ == "__main__":
    unittest.main()
