"""Check the first decision after the pass in the registered 45-second match."""
from argparse import ArgumentParser
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import sys
import unittest

from PIL import Image, ImageDraw


ORIGINAL = "3096616c85711da0076ffc70e27917c5a5172e2d86ceaf5df08a0c903052273d"
WAIT = "skip", {}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def history(args, camera, judge, moves):
    report = args.lab / "results.json"
    assert digest(report) == ORIGINAL
    pair = json.loads(report.read_bytes())
    folder = args.lab / "pairs/discs-trial"
    game = judge["judge"](folder, pair["players"]["trial"], moves)
    assert game == pair["boards"]["trial"] and game["placements"] == 17
    assert game["last_change"] == 339 and game["passes"] == [dict(frame=339, side="W")]
    assert len(game["legal"]["B"]) == 14 and not game["legal"]["W"]
    rows = list(map(json.loads, (folder / "turns.jsonl").read_bytes().splitlines()))
    packets, actions = {}, {}
    for frame in range(4, 345, 4):
        obs = camera["packet"]("discs", frame, "trial")
        row = rows[frame // 4 - 1]
        assert row["frame"] == frame and obs.last_action == row["previous"]
        assert sha256(obs.image).hexdigest() == row["image_sha256"]
        packets[frame], actions[frame] = obs, (row["tool"], row["params"])
    return packets, actions, game


def changed(cell, source=None, damage=False):
    obs = deepcopy(packets[340])
    image = Image.open(BytesIO(obs.image)).convert("RGB")
    x, y = 264 + 40 * cell, 56
    if damage:
        ImageDraw.Draw(image).rectangle((x+21, y, x+39, y+19), fill=(58, 135, 124))
    else:
        donor = Image.open(BytesIO(packets[332].image))
        sx = 264 + 40 * source
        image.paste(donor.crop((sx, y, sx+40, y+40)), (x, y))
    buffer = BytesIO()
    image.save(buffer, format="JPEG", quality=95)
    obs.image = buffer.getvalue()
    obs.frames = [(t, obs.image if i >= 2 else data) for i, (t, data) in enumerate(obs.frames)]
    return obs


class Pass(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        player = agent.Agent()
        cls.states = {}
        for frame in range(4, 337, 4):
            assert step(player, deepcopy(packets[frame])) == actions[frame], frame
            if frame in (332, 336):
                cls.states[frame] = deepcopy(player)

    def test_first_different_turn(self):
        self.assertEqual(actions[340], WAIT)
        player = deepcopy(self.states[336])
        tool, point = step(player, packets[340])
        self.assertEqual(tool, "click")
        position = game["history"][-1]["position"]
        self.assertIn(judge["square"](point), moves(position, "B"))
        self.assertFalse(moves(position, "W"))
        black, white = player.unfamiliar.discs.reading[0]
        self.assertEqual((black.bit_count(), white.bit_count()), (12, 25))

    def test_wait_for_confirmation(self):
        self.assertEqual(step(deepcopy(self.states[332]), packets[340]), WAIT)
        for change in ({"tool": "skip"}, {"ok": False}, {"frame": 340}, {"received_frame": 330},
                       {"run_frame": 332}, {"replaced": {"tool": "skip"}},
                       {"dropped": [{"code": "input_failed", "tool": "click"}]}, {"error": "late"}):
            player = deepcopy(self.states[332])
            bad = deepcopy(packets[336])
            bad.last_action.update(change)
            self.assertEqual(step(player, bad), WAIT, change)
            self.assertEqual(step(player, packets[340]), WAIT, change)

    def test_marked_square_has_to_be_ours(self):
        for obs in (changed(0, 1), changed(0, 0), changed(0, damage=True)):
            self.assertEqual(step(deepcopy(self.states[336]), obs), WAIT)

    def test_missing_or_extra_flip(self):
        for obs in (changed(1, 1), changed(3, 1)):
            self.assertEqual(step(deepcopy(self.states[336]), obs), WAIT)

    def test_reject_corrupt_frame(self):
        for problem in ("held", "clock", "frames", "size", "held_key"):
            obs = deepcopy(packets[340])
            if problem == "held":
                obs.held["buttons"] = ["left"]
            elif problem == "clock":
                obs.elapsed_s += .2
            elif problem == "frames":
                obs.frames = obs.frames[1:]
            elif problem == "size":
                obs.info["width"] += 8
            else:
                obs.held["keys"] = ["ArrowRight"]
            self.assertEqual(step(deepcopy(self.states[336]), obs), WAIT, problem)

    def test_no_duplicate(self):
        player = deepcopy(self.states[336])
        self.assertEqual(step(player, packets[340])[0], "click")
        self.assertEqual(player.unfamiliar.discs.decide(packets[344], agent.game_thumbnail), WAIT)

    def test_accepted_move_still_needs_the_seen_flips(self):
        player = deepcopy(self.states[336])
        discs = player.unfamiliar.discs
        mine, theirs = discs.expected
        discs.expected = mine ^ 2, theirs | 2
        self.assertEqual(step(player, packets[340]), WAIT)

    def test_old_click_is_not_a_receipt_for_this_picture(self):
        player = deepcopy(self.states[336])
        player.unfamiliar.discs.confirmed_click = 312
        self.assertEqual(step(player, packets[340]), WAIT)

    def test_finished_position_is_not_an_extra_turn(self):
        for mine, theirs in ("BW", "WB"):
            final = moves("." + theirs + mine * 62, mine)[0]
            self.assertFalse(moves(final, mine) or moves(final, theirs))
            masks = tuple(sum(1 << i for i, piece in enumerate(final) if piece == color)
                          for color in (mine, theirs))
            self.assertFalse(disc_board.our_turn_after(*masks, masks))

    def test_normal_turn_stays_with_opponent(self):
        for side in ("B", "W"):
            first = next(iter(moves(judge["START"], side).values()))
            masks = tuple(sum(1 << i for i, piece in enumerate(first) if piece == color)
                          for color in ("BW" if side == "B" else "WB"))
            self.assertTrue(disc_board.legal(*masks[::-1]))
            self.assertFalse(disc_board.our_turn_after(*masks, masks))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("modules", "kit", "study", "lab", "output"):
        cli.add_argument(key, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    import agent
    import disc_board
    from gga.protocol import Observation, tools, validate

    assert disc_board.native_chooser() is not None
    camera = run_path(str(args.study / "ground/test_board.py"),
                      init_globals=dict(args=args, Observation=Observation, tools=tools, validate=validate))
    judge = run_path(str(Path(__file__).resolve().parents[1] / "marked/whole.py"))
    moves = run_path(str(args.study.parent / "disc-placement/assess.py"))["moves"]
    step = camera["step"]
    packets, actions, game = history(args, camera, judge, moves)
    result = unittest.main(argv=["pass"], exit=False, verbosity=2).result
    if not result.wasSuccessful() or result.skipped:
        raise SystemExit(1)
    files = {key: digest(args.modules / key) for key in ("agent.py", "disc_board.py")}
    reply = step(deepcopy(Pass.states[336]), packets[340])
    with args.output.open("x") as out:
        print(json.dumps(dict(modules=files, tests=result.testsRun, successful=True, original=ORIGINAL,
                              matched=84, frame=340, reply=reply, legal=game["legal"]["B"]),
                         indent=2), file=out)
