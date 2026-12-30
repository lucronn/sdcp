"""Independent pictures, key delivery and episode boundaries for the board player."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import unittest

from PIL import Image, ImageDraw

TAP = "Only key: X. Press X to start or retry. [Tap] Turn"
GOAL = "Get the highest score you can. You can play again after game over."
RED, BLUE, GRAY, MINT = (202, 43, 61), (45, 83, 189), (74, 74, 74), (37, 135, 89)
# Two different pieces can face a ring approaching from the left.
LATER = {(0, 0): GRAY, (0, 1): MINT, (0, 2): RED, (1, 0): RED, (2, 0): BLUE}
EARLIER = {(0, 0): GRAY, (1, 0): MINT, (2, 0): RED, (0, -1): RED, (0, -2): BLUE}
OTHER = {(0, 0): GRAY, (-1, 0): MINT, (-2, 0): RED, (0, 1): RED, (0, 2): BLUE}


def picture(layout=None, marker=BLUE, origin=(249, 184), scale=8, quality=87, track=2):
    color = (235, 235, 235)
    width, height = 80 * scale, 50 * scale
    screen = Image.new("RGB", (width, height), color)
    if layout:
        pixel = ImageDraw.Draw(screen)
        x, y = origin
        pitch = 3 * scale
        lane = y + pitch * track
        tint = tuple((level + 235) // 2 for level in marker)
        pixel.line((width // 6, lane, 5 * width // 6, lane), fill=tint, width=scale)

        def ring(u, v, shade, hole):
            cx, cy = x + pitch * u, y + pitch * v
            for size, fill in ((pitch, shade), (scale, hole)):
                radius = size // 2
                pixel.rectangle((cx - radius, cy - radius, cx + radius - 1, cy + radius - 1), fill)
        ring(-5, track, marker, tint)
        for (u, v), shade in layout.items():
            ring(u, v, shade, tint if v == track else color)
    out = BytesIO()
    screen.save(out, format="JPEG", quality=quality)
    return out.getvalue()


def step(session, pictures, problem=None):
    obs = session.observe()
    if isinstance(pictures, bytes):
        pictures = [pictures] * 4
    obs.frames[:] = [((obs.frame - 3 + i) / 20, payload) for i, payload in enumerate(pictures)]
    obs.image = pictures[-1]
    if problem:
        problem(obs)
    return session.reply(obs)


def delivery(player, marker=BLUE, problem=None):
    game = timing.Game(player, TAP, GOAL)
    still = picture()
    first = picture(EARLIER, marker)
    partial = picture(dict(list(EARLIER.items())[:3]), marker)
    assert step(game, still) == "press_key"
    assert step(game, still) == "skip"
    assert step(game, [still, partial, first, first]) == "skip"
    for _ in range(4):
        assert step(game, first) == "skip"
    assert step(game, first) == "press_key"
    assert game.tick == 32
    assert step(game, first, problem) == "skip"
    return game


class BoardTests(unittest.TestCase):
    def test_direction_location_and_noise(self):
        for origin, scale in (((242, 166), 7), ((351, 205), 9), ((275, 148), 8)):
            for prior, direction in ((EARLIER, 1), (OTHER, -1)):
                with self.subTest(origin=origin, direction=direction):
                    def sample(layout):
                        return agent.RingBoard.read(picture(layout, origin=origin, scale=scale, quality=73))
                    fit = agent.BoardTurn.learn(sample(prior), sample(LATER))
                    self.assertEqual(fit.direction, direction)
                    self.assertLessEqual(max(abs(a - b) for a, b in zip(origin, fit.center)), 1)

    def test_guide_across_gray_pivot(self):
        layout = LATER | {(0, 0): (102, 102, 102)}
        board = agent.RingBoard.read(picture(layout, marker=(244, 190, 0), track=0))
        self.assertIsNotNone(board)
        grid = board.grid((249, 184))
        self.assertIsNotNone(grid)
        self.assertEqual(grid.keys(), layout.keys())

    def test_conflicts(self):
        before = agent.RingBoard.read(picture(EARLIER))
        for after in (picture(EARLIER), picture(), picture(LATER, RED), picture(LATER | {(0, 1): BLUE})):
            self.assertIsNone(agent.BoardTurn.learn(before, agent.RingBoard.read(after)))

    def test_ambiguous_direction(self):
        a = {(0, 0): BLUE, (0, 1): RED, (0, -1): RED, (0, 2): MINT, (0, -2): MINT}
        b = {(0, 0): BLUE, (1, 0): RED, (-1, 0): RED, (2, 0): MINT, (-2, 0): MINT}
        left, right = agent.RingBoard.read(picture(a)), agent.RingBoard.read(picture(b))
        self.assertTrue(left and right)
        self.assertIsNone(agent.BoardTurn.learn(left, right))

    def test_color_changes_action(self):
        player = agent.Agent()
        blue = delivery(player)
        self.assertEqual(step(blue, picture(LATER)), "press_key")
        state = player.unfamiliar.timing
        self.assertEqual(state.turn.direction, 1)
        self.assertEqual((state.attempts, state.count, state.launch), (1, 0, 8))
        self.assertFalse(state.pending)
        self.assertEqual(step(blue, picture(LATER)), "skip")
        self.assertEqual(step(blue, picture(OTHER)), "skip")
        red = delivery(player, RED)
        self.assertIsNone(player.unfamiliar.timing.turn)
        self.assertEqual(red.sent, blue.sent[:len(red.sent)])
        self.assertEqual(step(red, picture(LATER, RED)), "skip")
        self.assertIsNot(player.unfamiliar.timing, state)
        self.assertEqual(player.unfamiliar.timing.turn.direction, 1)

    def test_wrong_delay_and_early_motion(self):
        for delay in (0, 2, 3, 4):
            player = agent.Agent()
            if delay:
                game = delivery(player)
                after = [picture(EARLIER)] * (delay - 1) + [picture(LATER)] * (5 - delay)
                self.assertEqual(step(game, after), "skip")
            else:
                def moved(obs):
                    obs.image = picture(LATER)
                    obs.frames[-1] = obs.elapsed_s, obs.image
                game = delivery(player, problem=moved)
                self.assertEqual(step(game, picture(LATER)), "skip")
            self.assertIsNone(player.unfamiliar.timing.turn)

    def test_invalid_input_history(self):
        def refused(obs):
            obs.last_action["refused"] = True

        def lost_frame(obs):
            obs.frames.pop(0)

        def missing_press(obs):
            obs.held["keys"] = []
        for fault in (refused, lost_frame, missing_press):
            player = agent.Agent()
            game = delivery(player, problem=fault)
            self.assertEqual(step(game, picture(LATER)), "skip")
            self.assertTrue(player.unfamiliar.timing.interrupted)
            self.assertIsNone(player.unfamiliar.timing.turn)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for field in ("modules", "kit", "benchmarks"):
        parser.add_argument(field, type=lambda p: Path(p).resolve())
    args = parser.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit), str(args.benchmarks / "round-entry/one-key")]
    import agent
    from gga import protocol
    import test_timing as timing

    assert Path(agent.__file__).parent.resolve() == args.modules
    assert Path(protocol.__file__).resolve().parents[1] == args.kit
    timing.protocol = protocol
    timing.controls = protocol.tools(640, 400)
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(BoardTests))
    assert result.wasSuccessful() and not result.skipped and not result.expectedFailures
    print(json.dumps(dict(tests=result.testsRun, agent=sha256(Path(agent.__file__).read_bytes()).hexdigest())))
