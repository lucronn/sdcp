"""Check turn order, delayed replies and a covered grid on recorded SDK observations."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from time import perf_counter_ns
import unittest

import numpy as np
from PIL import Image


KEYS = {"columns": "Enter", "discs": "Space", "field": "Enter"}
WAIT = "skip", {}
LATENCIES = []


def packet(game, number, role="proof"):
    root = args.lab / "pairs" / (game + "-" + role)
    index = number // 4 - 1
    picture = json.loads((root / "pictures.json").read_bytes())[index]
    row = json.loads((root / "camera-requests.jsonl").read_text().splitlines()[index])
    assert row["frame"] == picture["frame"] == number and not row["history"]

    def jpeg(digest):
        data = (root / "pictures" / (digest + ".jpg")).read_bytes()
        assert sha256(data).hexdigest() == digest
        return data

    frames = [(t, jpeg(key)) for t, key in picture["recent"]]
    assert frames[-1][1] == jpeg(picture["image"])
    return Observation(frame=number, image=frames[-1][1], frames=frames,
                       held=picture["held"], elapsed_s=picture["seconds"], **row["fields"])


def step(player, obs):
    size = obs.info["width"], obs.info["height"]
    catalog = tools(*size)
    start = perf_counter_ns()
    reply = player.step(obs, catalog)
    elapsed = (perf_counter_ns() - start) / 1e6
    LATENCIES.append(elapsed)
    assert elapsed < 200, (obs.frame, elapsed)
    return reply.tool, validate(reply.tool, reply.params, *size)


def gray(number):
    with Image.open(BytesIO(packet("field", number).image)) as picture:
        return np.asarray(picture.convert("L"), dtype=np.int16)


def cell(game, point):
    # The recorded camera, in original pixels. Keep these bounds out of the player.
    left, top, pitch = {"columns": (152, 85, 48), "discs": (160, 56, 40),
                        "field": (212, 46, 34)}[game]
    return (point["y"] - top) // pitch, (point["x"] - left) // pitch


class BoardEvidence(unittest.TestCase):
    def start(self, game):
        player = agent.Agent()
        self.assertEqual(step(player, packet(game, 4)), ("press_key", {"key": KEYS[game]}))
        self.assertEqual(step(player, packet(game, 8)), WAIT)
        return player

    def first_move(self, player, game, frame):
        if game == "field":
            self.assertEqual(step(player, packet(game, frame - 4)), WAIT)
        tool, point = step(player, packet(game, frame))
        self.assertEqual(tool, "click")
        if game == "columns":
            row, column = cell(game, point)
            self.assertIn(row, range(6))
            self.assertEqual(column, 3)
        else:
            self.assertEqual(cell(game, point), (2, 3) if game == "discs" else (0, 0))
        return point

    def test_openings_through_first_divergence(self):
        for game, key in KEYS.items():
            with self.subTest(game=game):
                trial = packet(game, 4, "trial")
                self.assertEqual(trial.image, packet(game, 4).image)
                self.assertEqual(step(agent.Agent(), trial), ("press_key", {"key": key}))
                self.first_move(self.start(game), game, 16 if game == "field" else 12)

    def test_recorded_move_and_verified_reply(self):
        # Independently sample the settled screen at the proof player's first click.
        # Its click must refer to the same game move before reading the reply.
        for game, first, reply in (("columns", 12, 44), ("discs", 20, 48), ("field", 20, 40)):
            with self.subTest(game=game):
                player = self.start(game)
                point = self.first_move(player, game, first)
                receipt = packet(game, first + 4)
                self.assertEqual(receipt.last_action["tool"], "click")
                self.assertTrue(receipt.last_action["ok"])
                actual = cell(game, receipt.program[0])
                self.assertEqual(cell(game, point)[1:] if game == "columns" else cell(game, point),
                                 actual[1:] if game == "columns" else actual)
                for frame in range(first + 4, reply, 4):
                    self.assertEqual(step(player, packet(game, frame)), WAIT, frame)
                tool, target = step(player, packet(game, reply))
                self.assertEqual(tool, "click")
                location = cell(game, target)
                if game == "columns":
                    self.assertEqual(player.unfamiliar.columns.confirmed, (1 << 21, 1 << 22))
                    self.assertIn(location[0], range(6))
                    self.assertIn(location[1], range(7))
                elif game == "discs":
                    self.assertIn(location, {(2, 1), (3, 2), (4, 5), (5, 4)})
                else:
                    board = player.unfamiliar.minefield.board
                    self.assertEqual(board.count(COVERED), 108)
                    self.assertEqual(board[:4], (0, 0, 0, 1))
                    self.assertEqual(board[12:16], (0, 1, 1, 2))
                    self.assertIn(location, {(2, 3), (2, 4), (3, 2), (4, 2)})

    def test_coordinated_turn_assignment(self):
        for turn in ("You control jade and move first", "You are teal and play first",
                     "You use the amber tokens and drop first", "You play as orange and go first"):
            obs = packet("columns", 4)
            obs.info["description"] = turn + " against " + obs.info["description"].partition(" against ")[2]
            self.assertEqual(step(agent.Agent(), obs), ("press_key", {"key": "Enter"}), turn)

    def test_scoped_wait_in_either_field(self):
        for game in ("columns", "discs"):
            for field in ("controls", "description"):
                for wait in ("After your move, wait for your opponent’s turn.",
                             "After you place a token, wait for the rival's reply.",
                             "After every placement wait until the CPU responds."):
                    with self.subTest(game=game, field=field, wait=wait):
                        obs = packet(game, 4)
                        obs.info["controls"] = obs.info["controls"].split(" Wait")[0].split(" After")[0]
                        obs.info[field] += " " + wait
                        self.assertEqual(step(agent.Agent(), obs), ("press_key", {"key": KEYS[game]}))

    def test_named_disc_and_response(self):
        for own, other, allowed in (("black", "white", True), ("black", "black", False),
                                    ("white", "white", False), ("white", "black", False)):
            obs = packet("discs", 4)
            controls = obs.info["controls"].partition(" After")[0]
            obs.info["controls"] = controls + f" After placing your {own} disc, wait for {other} to play."
            self.assertEqual(step(agent.Agent(), obs), ("press_key", {"key": "Space"}) if allowed else WAIT)

    def test_opponent_first_or_inconsistent_order(self):
        for game in ("columns", "discs"):
            for condition in ("The rival goes first.", "The computer plays white and goes first.",
                              "You play black and go second.", "The computer moves before you.",
                              "Yellow goes second." if game == "columns" else "Black moves second."):
                obs = packet(game, 4)
                obs.info["description"] += " " + condition
                self.assertEqual(step(agent.Agent(), obs), WAIT, condition)

    def test_immediate_and_qualified_wait(self):
        for game in ("columns", "discs"):
            for condition in ("Wait until the computer moves before starting.",
                              "After placing your disc, wait for permission.",
                              "After your move, wait for the CPU to reply or for the signal.",
                              "After your move, wait for the computer's reply if the bell sounds.",
                              "Before your first move, wait for the opponent to play."):
                obs = packet(game, 4)
                obs.info["controls"] = condition + " " + obs.info["controls"]
                self.assertEqual(step(agent.Agent(), obs), WAIT, condition)

    def test_conflicting_commands_and_restrictions(self):
        for game in KEYS:
            for field in ("controls", "description"):
                for condition in ("Wait for permission.", "Do not click until I say.",
                                  "Press Space to play.", "Click only when the light is green.",
                                  "Right-click to reveal.", "Starting is disabled."):
                    with self.subTest(game=game, field=field, condition=condition):
                        obs = packet(game, 4)
                        obs.info[field] += " " + condition
                        self.assertEqual(step(agent.Agent(), obs), WAIT)

    def test_missing_or_refused_start(self):
        for game in KEYS:
            for failure in ({}, {"ok": False}, {"frame": 4}, {"tool": "click"}):
                player = agent.Agent()
                self.assertEqual(step(player, packet(game, 4))[0], "press_key")
                obs = packet(game, 8)
                obs.last_action = dict(obs.last_action, **failure) if failure else {}
                self.assertEqual(step(player, obs), WAIT)
                for frame in (12, 16):
                    self.assertEqual(step(player, packet(game, frame)), WAIT)

    def test_invalid_click_receipt(self):
        for game, first, reply in (("columns", 12, 44), ("discs", 20, 48), ("field", 20, 40)):
            player = self.start(game)
            self.first_move(player, game, first)
            obs = packet(game, first + 4)
            obs.last_action["frame"] = first
            self.assertEqual(step(player, obs), WAIT)
            for frame in (reply, reply + 4):
                self.assertEqual(step(player, packet(game, frame)), WAIT)

    def test_unsupported_or_stale_move(self):
        for game in KEYS:
            for fault in ("held", "pending", "stale", "missing", "short", "preview"):
                with self.subTest(game=game, fault=fault):
                    player = self.start(game)
                    if game == "field":
                        self.assertEqual(step(player, packet(game, 12)), WAIT)
                    obs = packet(game, 16 if game == "field" else 12)
                    if fault == "held":
                        obs.held["buttons"] = ["left"]
                    elif fault == "pending":
                        obs.program = [{"keys": [KEYS[game]]}]
                    elif fault == "stale":
                        obs.frames[-1] = (0, obs.image)
                    elif fault == "missing":
                        obs.image = b""
                    elif fault == "short":
                        obs.frames.pop(0)
                    else:
                        obs.image = packet(game, 4).image
                        obs.frames = [(t, obs.image) for t, _ in obs.frames]
                    self.assertEqual(step(player, obs), WAIT)

    def test_active_grid_with_persistent_heading(self):
        player = agent.Agent()
        live = packet("field", 12, "trial")
        self.assertFalse(agent.key_prompt(live.image, "Enter", verify_letters=True))
        self.assertEqual(step(player, live), WAIT)
        self.assertEqual(step(player, packet("field", 16, "trial")), ("click", {"x": 229, "y": 63}))

    def test_recover_last_row_and_column_after_translation(self):
        original = gray(12)
        for dx, dy in ((0, 0), (-40, -16), (8, 6)):
            grid = opening_grid(np.roll(original, (dy, dx), axis=(0, 1)))
            self.assertEqual((grid.width, len(grid.ys) - 1), (12, 10))
            self.assertEqual(grid.center(9, 11), {"x": 603 + dx, "y": 369 + dy})

    def test_reject_incomplete_or_partially_revealed_grid(self):
        self.assertIsNone(opening_grid(gray(28)))
        missing = gray(12).copy()
        missing[353:385, 587:619] = 25
        self.assertIsNone(opening_grid(missing))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("modules", "kit", "lab", "output"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    import agent
    from minefield import COVERED, opening_grid
    from gga.protocol import Observation, tools, validate

    result = unittest.main(argv=["board"], verbosity=2, exit=False).result
    passed = result.wasSuccessful() and result.testsRun == 14 and not result.skipped
    pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
            for name in ("agent.py", "column_game.py", "disc_board.py", "minefield.py", "action_receipt.py")}
    print(f"{len(LATENCIES)} decisions, slowest {max(LATENCIES):.2f} ms")
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=passed), indent=2), file=stream)
    if not passed:
        sys.exit(1)
