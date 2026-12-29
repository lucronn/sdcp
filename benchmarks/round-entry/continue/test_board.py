"""Check side assignments and extended board play on the recorded SDK cameras."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest


KEYS = {"columns": "Enter", "discs": "Space"}
WAIT = "skip", {}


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
    reply = player.step(obs, tools(*size))
    return reply.tool, validate(reply.tool, reply.params, *size)


class ColumnTurns(unittest.TestCase):
    def test_open_and_play(self):
        # The two cameras diverge at the launch and the first placement respectively.
        trial = packet("columns", 4, "trial")
        first = "press_key", {"key": KEYS["columns"]}
        self.assertEqual(step(agent.Agent(), trial), first)
        player = agent.Agent()
        self.assertEqual(step(player, packet("columns", 4)), first)
        self.assertEqual(step(player, packet("columns", 8)), WAIT)
        action, point = step(player, packet("columns", 12))
        self.assertEqual(action, "click")
        self.assertTrue(403 <= point["x"] < 455 and 60 <= point["y"] < 372)

    def test_recorded_drop_and_reply(self):
        # Start a separate reader at the proof camera's own acknowledged drop.
        receipt = packet("columns", 20)
        self.assertEqual(receipt.last_action["tool"], "click")
        self.assertTrue(receipt.last_action["ok"])
        board = ColumnGame()
        picture = agent.game_thumbnail(receipt.image, 600)
        board.grid = board_grid(picture, agent.square_faces)
        board.empty = cell_colors(picture, board.grid)
        col = (receipt.program[0]["x"] - 247) // 52
        board.request = col, 0
        for number in range(20, 48, 4):
            obs = packet("columns", number)
            self.assertEqual(board.decide(obs, agent.game_thumbnail, agent.square_faces), WAIT)
        reply = packet("columns", 48)
        action, point = board.decide(reply, agent.game_thumbnail, agent.square_faces)
        self.assertEqual(action, "click")
        self.assertEqual(board.confirmed, (1 << (7 * col), 1 << 21))
        self.assertIn((point["x"] - 247) // 52, dict(legal_drops(sum(board.confirmed))))
        self.assertTrue(60 <= point["y"] < 372)

    def launch(self, roles, *, wait="the elm to move", extra="", swapped=False):
        obs = packet("columns", 4, "trial")
        controls = obs.info["controls"].replace("the moon to move", wait)
        goal = roles + " " + obs.info["description"].partition(". ")[2] + " " + extra
        if swapped:
            controls, goal = goal, controls
        obs.info.update(controls=controls, description=goal)
        return step(agent.Agent(), obs)

    def test_aliases_across_fields(self):
        for roles in ("Play the oak against the CPU’s elm.", "You are oak. Your rival is elm.",
                      "You control oak. The AI controls the elm.", "Play as oak against your opponent's elm."):
            for swapped in (False, True):
                with self.subTest(roles=roles, swapped=swapped):
                    self.assertEqual(self.launch(roles, swapped=swapped), ("press_key", {"key": "Enter"}))

    def test_reversed_and_unassigned_names(self):
        for roles in ("Play the elm against the computer's oak.", "You play elm. The opponent is elm.",
                      "The elm is a symbol.", "You control elm.", "Play oak against the CPU's elm. You are elm.",
                      "You are oak. The CPU controls elm. The opponent plays pine."):
            with self.subTest(roles=roles):
                self.assertEqual(self.launch(roles), WAIT)

    def test_opponent_turn_or_control_conflict(self):
        for extra in ("The elm goes first.", "The elm begins.", "The oak goes second.",
                      "The elm moves before you.", "You move second.", "Press Space to play.",
                      "Do not press Enter.", "Only when the gate is open.", "Wait for permission."):
            with self.subTest(extra=extra):
                self.assertEqual(self.launch("Play oak against the computer's elm.", extra=extra), WAIT)

    def test_immediate_or_conditional_wait(self):
        for wait in ("the oak to move", "a signal", "the elm to move before you start",
                     "the elm to move if the gate opens", "the elm to move or the bell"):
            with self.subTest(wait=wait):
                self.assertEqual(self.launch("Play oak against the computer's elm.", wait=wait), WAIT)

    def test_missing_or_refused_start_receipt(self):
        for failure in ({}, {"ok": False}, {"frame": 4}, {"tool": "click"}):
            player = agent.Agent()
            self.assertEqual(step(player, packet("columns", 4))[0], "press_key")
            obs = packet("columns", 8)
            obs.last_action = dict(obs.last_action, **failure) if failure else {}
            self.assertEqual(step(player, obs), WAIT)
            self.assertEqual(step(player, packet("columns", 12)), WAIT)


class DiscTurns(unittest.TestCase):
    def disc(self, number):
        return packet("discs", number, "trial")

    def opening(self):
        player = agent.Agent()
        self.assertEqual(step(player, self.disc(4)), ("press_key", {"key": KEYS["discs"]}))
        self.assertEqual(step(player, self.disc(8)), WAIT)
        self.assertEqual(step(player, self.disc(12)), ("click", {"x": 170, "y": 155}))
        return player

    def test_moves_through_first_divergence(self):
        player = self.opening()
        for number in range(16, 32, 4):
            self.assertEqual(step(player, self.disc(number)), WAIT)
        action, point = step(player, self.disc(32))
        self.assertEqual(action, "click")
        row, col = (point["y"] - 56) // 40, (point["x"] - 30) // 40
        self.assertIn((row, col), {(2, 1), (3, 2), (4, 5), (5, 4)})

    def test_verified_highlighted_board(self):
        opening = OTHER_DIAGONAL, DIAGONAL
        placed = place(*opening, 1 << 19)
        reply = place(*placed[::-1], 1 << 18)[::-1]
        self.assertEqual(legal(*reply).bit_count(), 4)
        for width in (480, 512, 640):
            for frame, board in ((12, opening), (20, placed), (32, reply)):
                image = agent.game_thumbnail(self.disc(frame).image, width)
                self.assertEqual(read_board(image)[0], board)

    def test_invalid_click_receipt(self):
        for failure in ({}, {"ok": False}, {"frame": 12}, {"tool": "skip"},
                        {"dropped": [{"code": "input_failed"}]}):
            player = self.opening()
            obs = self.disc(16)
            obs.last_action = dict(obs.last_action, **failure) if failure else {}
            self.assertEqual(step(player, obs), WAIT)
            self.assertEqual(step(player, self.disc(32)), WAIT)

    def test_unreliable_reply(self):
        for fault in ("absent", "stale", "short", "held", "queued", "old_board"):
            player = self.opening()
            self.assertEqual(step(player, self.disc(16)), WAIT)
            obs = self.disc(32)
            if fault == "absent":
                obs.image = b""
            elif fault == "stale":
                obs.frames[-1] = (0, obs.image)
            elif fault == "short":
                obs.frames.pop(0)
            elif fault == "held":
                obs.held["buttons"] = ["left"]
            elif fault == "queued":
                obs.program = [{"keys": ["Space"]}]
            else:
                obs.image = self.disc(12).image
                obs.frames = [(t, obs.image) for t, _ in obs.frames]
            self.assertEqual(step(player, obs), WAIT, fault)

    def test_conflicting_color_or_turn(self):
        for extra in ("You play white.", "The computer goes first.", "Black moves second.",
                      "White plays before you.", "The computer, who plays black, goes second."):
            obs = self.disc(4)
            obs.info["description"] += " " + extra
            self.assertEqual(step(agent.Agent(), obs), WAIT, extra)

    def test_other_side_moves_only_after_black(self):
        reader = DiscPlayer("white")
        self.assertEqual(reader.decide(self.disc(12), agent.game_thumbnail), WAIT)
        action, point = reader.decide(self.disc(20), agent.game_thumbnail)
        self.assertEqual(action, "click")
        row, col = (point["y"] - 56) // 40, (point["x"] - 30) // 40
        self.assertIn((row, col), {(2, 2), (2, 4), (4, 2)})

    def test_wrong_first_placement(self):
        reader = DiscPlayer("black")
        reader.expected = place(OTHER_DIAGONAL, DIAGONAL, 1 << 26)
        self.assertEqual(reader.decide(self.disc(32), agent.game_thumbnail), WAIT)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("modules", "kit", "lab", "output"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    import agent
    from column_game import ColumnGame, board_grid, cell_colors, legal_drops
    from disc_board import DIAGONAL, OTHER_DIAGONAL, DiscPlayer, legal, place, read_board
    from gga.protocol import Observation, tools, validate

    result = unittest.main(argv=["board"], verbosity=2, exit=False).result
    passed = result.wasSuccessful() and result.testsRun == 14 and not result.skipped
    pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
            for name in ("agent.py", "column_game.py", "disc_board.py", "action_receipt.py")}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=passed), indent=2), file=stream)
    if not passed:
        sys.exit(1)
