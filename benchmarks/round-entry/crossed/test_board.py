"""Verify launches, legal placements and opponent replies on both recorded boards."""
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


class BoardTurns(unittest.TestCase):
    def start(self, game):
        player = agent.Agent()
        self.assertEqual(step(player, packet(game, 4)), ("press_key", {"key": KEYS[game]}))
        self.assertEqual(step(player, packet(game, 8)), WAIT)
        return player

    def assert_move(self, player, obs, game, first=True):
        action, point = step(player, obs)
        self.assertEqual(action, "click")
        x, y = point["x"], point["y"]
        if game == "columns":
            self.assertTrue(130 <= x < 494 and 62 <= y < 374)
            if first:
                self.assertTrue(286 <= x < 338)
        else:
            row, col = (y - 56) // 40, (x - 24) // 40
            self.assertIn((row, col), {(2, 3)} if first else {(2, 1), (3, 2), (4, 5), (5, 4)})

    def test_matching_openings(self):
        for game, key in KEYS.items():
            trial = packet(game, 4, "trial")
            self.assertEqual(trial.image, packet(game, 4).image)
            self.assertEqual(step(agent.Agent(), trial), ("press_key", {"key": key}))
            self.assert_move(self.start(game), packet(game, 12), game)

    def test_wait_for_landing_and_reply(self):
        # Sample the settled opening at the proof camera's first placement.
        for game, first, reply in (("columns", 20, 52), ("discs", 16, 40)):
            with self.subTest(game=game):
                player = self.start(game)
                self.assert_move(player, packet(game, first), game)
                for frame in range(first + 4, reply, 4):
                    self.assertEqual(step(player, packet(game, frame)), WAIT, frame)
                self.assert_move(player, packet(game, reply), game, first=False)

    def test_prior_variants(self):
        prompts = Path(__file__).resolve().parents[1] / "launch/prompts"
        for game, key in KEYS.items():
            cases = json.loads((prompts / (game + ".json")).read_bytes())
            for group, rows in cases.items():
                for row in rows:
                    with self.subTest(game=game, brief=row):
                        player = agent.Agent()
                        first = packet(game, 4, "trial")
                        first.info.update(row)
                        if group == "adverse":
                            self.assertEqual(step(player, first), WAIT)
                            continue
                        self.assertEqual(step(player, first), ("press_key", {"key": key}))
                        pending, active = packet(game, 8), packet(game, 12)
                        pending.info.update(row)
                        active.info.update(row)
                        self.assertEqual(step(player, pending), WAIT)
                        self.assert_move(player, active, game)

    def test_subsequent_turn_across_fields(self):
        for game, key in KEYS.items():
            for field in ("description", "controls"):
                for reminder in ("Wait for the rival's turn before placing another piece.",
                                 "Wait for your opponent to respond after every move.",
                                 "Wait for the CPU to move before making your next move."):
                    with self.subTest(game=game, field=field, reminder=reminder):
                        obs = packet(game, 4)
                        obs.info["controls"] = obs.info["controls"].partition(" Wait")[0]
                        obs.info[field] += " " + reminder
                        self.assertEqual(step(agent.Agent(), obs), ("press_key", {"key": key}))

    def test_color_must_name_other_player(self):
        for color in ("white", "black", "red"):
            obs = packet("discs", 4)
            obs.info["controls"] = obs.info["controls"].replace("for white", "for " + color)
            expected = ("press_key", {"key": "Space"}) if color == "white" else WAIT
            self.assertEqual(step(agent.Agent(), obs), expected)

    def test_real_wait(self):
        for game in KEYS:
            for reminder in ("Wait for white to reply before starting.",
                             "Wait for the opponent to play before your first move.",
                             "Wait for permission before taking another turn.",
                             "Wait for the CPU to reply before placing another if the light is on.",
                             "Wait for the computer to reply or for the board to unlock."):
                with self.subTest(game=game, reminder=reminder):
                    obs = packet(game, 4)
                    obs.info["controls"] += " " + reminder
                    self.assertEqual(step(agent.Agent(), obs), WAIT)

    def test_conflicting_brief(self):
        for game in KEYS:
            for guard in ("The computer takes the first move.", "You go second.", "The CPU opens.",
                          "Press Enter to begin.", "Never use Space.", "The game starts automatically.",
                          "Only after the signal.", "Starting is disabled."):
                with self.subTest(game=game, guard=guard):
                    obs = packet(game, 4)
                    obs.info["description"] += " " + guard
                    self.assertEqual(step(agent.Agent(), obs), WAIT)

    def test_release_and_transition(self):
        for game in KEYS:
            for failure in ("stale", "held", "pending", "unchanged", "incomplete"):
                player = self.start(game)
                obs = packet(game, 12)
                if failure == "stale":
                    obs.frames[-1] = (0, obs.image)
                elif failure == "held":
                    obs.held["keys"] = [KEYS[game]]
                elif failure == "pending":
                    obs.program_left_s = .1
                elif failure == "unchanged":
                    obs.image = packet(game, 4).image
                    obs.frames = [(t, obs.image) for t, _ in obs.frames]
                else:
                    obs.frames.pop(0)
                self.assertEqual(step(player, obs), WAIT)

    def test_denied_start(self):
        for game in KEYS:
            player = agent.Agent()
            self.assertEqual(step(player, packet(game, 4))[0], "press_key")
            receipt = packet(game, 8)
            receipt.last_action["ok"] = False
            self.assertEqual(step(player, receipt), WAIT)
            self.assertEqual(step(player, packet(game, 12)), WAIT)

    def test_stale_click_receipt(self):
        for game, first, reply in (("columns", 20, 52), ("discs", 16, 40)):
            player = self.start(game)
            self.assert_move(player, packet(game, first), game)
            receipt = packet(game, first + 4)
            receipt.last_action["frame"] = first
            self.assertEqual(step(player, receipt), WAIT)
            self.assertEqual(step(player, packet(game, reply)), WAIT)

    def test_stale_reply(self):
        for game, first, reply in (("columns", 20, 52), ("discs", 16, 40)):
            player = self.start(game)
            self.assert_move(player, packet(game, first), game)
            self.assertEqual(step(player, packet(game, first + 4)), WAIT)
            stale = packet(game, reply)
            stale.frames[-1] = (0, stale.image)
            self.assertEqual(step(player, stale), WAIT)
            self.assert_move(player, packet(game, reply + 4), game, first=False)

    def test_partial_or_extra_hints(self):
        image = agent.game_thumbnail(packet("discs", 12).image, 512)
        self.assertEqual(read_board(image)[0], (OTHER_DIAGONAL, DIAGONAL))
        dot = image.crop((125, 119, 138, 132))
        extra = image.copy()
        extra.paste(dot, (93, 119))
        self.assertIsNone(read_board(extra))
        image.paste(image.getpixel((123, 117)), (125, 119, 138, 132))
        self.assertIsNone(read_board(image))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("modules", "kit", "lab", "output"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    import agent
    from disc_board import DIAGONAL, OTHER_DIAGONAL, read_board
    from gga.protocol import Observation, tools, validate

    result = unittest.main(argv=["board"], verbosity=2, exit=False).result
    passed = result.wasSuccessful() and result.testsRun == 12 and not result.skipped
    pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
            for name in ("agent.py", "column_game.py", "disc_board.py", "action_receipt.py")}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=passed), indent=2), file=stream)
    if not passed:
        sys.exit(1)
