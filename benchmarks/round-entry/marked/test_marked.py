"""Replay the entire opening through the missed reply. Exercise the ordinary SDK entry point."""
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


ORIGINAL = "ba37d25090b5592105d7de7b1b4bf163c9726c419f28f951b7f680d7d2cba247"
WAIT = "skip", {}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def tile(index):
    row, col = divmod(index, 8)
    left = judge["LEFT"] + judge["PITCH"] * col
    top = judge["TOP"] + judge["PITCH"] * row
    return left + 1, top + 1, left + 39, top + 39


def altered(target, substitute):
    obs = deepcopy(packets[232])
    with Image.open(BytesIO(obs.image)) as source:
        image = source.convert("RGB")
    if substitute == "gap":
        ImageDraw.Draw(image).rectangle((564, 298, 581, 316), fill=(58, 135, 124))
    else:
        image.paste(image.crop(tile(substitute)), tile(target))
    stream = BytesIO()
    image.save(stream, format="JPEG", quality=95)
    obs.image = stream.getvalue()
    obs.frames[-1] = (obs.frames[-1][0], obs.image)
    return obs


def history():
    report = args.lab / "results.json"
    assert digest(report) == ORIGINAL
    card = json.loads(report.read_bytes())["games"]["discs"]["players"]["trial"]
    folder = args.lab / "pairs/discs-trial"
    match = judge["judge"](folder, card, moves)
    assert match["placements"] == 11 and (match["black"], match["white"]) == (1, 25)
    assert not match["terminal"] and len(match["legal"]["B"]) == 8
    assert match["history"][-1]["square"] == "h7" and match["last_change"] == 232
    entries = list(map(json.loads, (folder / "turns.jsonl").read_bytes().splitlines()))
    obs, replies = {}, {}
    for frame in range(4, 237, 4):
        packet = camera["packet"]("discs", frame, "trial")
        row = entries[frame // 4 - 1]
        assert row["frame"] == frame and row["previous"] == packet.last_action
        assert sha256(packet.image).hexdigest() == row["image_sha256"]
        obs[frame] = packet
        replies[frame] = row["tool"], row["params"]
    return obs, replies, match


class MarkedReply(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        player = agent.Agent()
        cls.states = {}
        for frame in range(4, 229, 4):
            assert step(player, deepcopy(packets[frame])) == actions[frame], frame
            if frame in (212, 216, 228):
                cls.states[frame] = deepcopy(player)

    def test_first_change_is_legal(self):
        player = deepcopy(self.states[228])
        self.assertEqual(actions[232], WAIT)
        tool, point = step(player, packets[232])
        self.assertEqual(tool, "click")
        square = judge["square"](point)
        before = match["history"][-1]["position"]
        self.assertIn(square, moves(before, "B"))
        board = player.unfamiliar.discs.reading[0]
        for mask, side in zip(board, "BW", strict=True):
            self.assertEqual(mask, sum(1 << i for i, color in enumerate(before) if color == side))

    def test_picture_does_not_trigger_twice(self):
        player = deepcopy(self.states[228])
        self.assertEqual(step(player, packets[232])[0], "click")
        discs = player.unfamiliar.discs
        self.assertEqual(discs.decide(packets[236], agent.game_thumbnail), WAIT)

    def test_prediction_alone_cannot_replace_a_seen_placement(self):
        player = deepcopy(self.states[216])
        self.assertEqual(step(player, packets[232]), WAIT)

    def test_rejected_or_misdated_click(self):
        for fault in ({"replaced": True}, {"ok": False}, {"tool": "skip"}, {"run_frame": 212}):
            player = deepcopy(self.states[212])
            packet = deepcopy(packets[216])
            packet.last_action.update(fault)
            for obs in (packet, packets[220], packets[232]):
                self.assertEqual(step(player, obs), WAIT, fault)

    def test_stale_changed_size_and_incomplete_packets(self):
        for fault in ("time", "size", "short", "held", "last"):
            player = deepcopy(self.states[228])
            obs = deepcopy(packets[232])
            if fault == "time":
                obs.frame, obs.elapsed_s = 220, 11.0
                obs.frames = [((217+i)/20, jpeg) for i, (_, jpeg) in enumerate(obs.frames)]
            elif fault == "size":
                obs.info["width"] *= 2
                obs.info["height"] *= 2
            elif fault == "short":
                obs.frames.pop(0)
            elif fault == "held":
                obs.held["buttons"] = ["left"]
            else:
                obs.frames[-1] = obs.frames[-1][0], packets[220].image
            self.assertEqual(step(player, obs), WAIT, fault)

    def test_wrong_color_and_missing_flips(self):
        for target, source in ((55, 36), (55, 0), (46, 36), (37, 36), (28, 36)):
            self.assertEqual(step(deepcopy(self.states[228]), altered(target, source)), WAIT)

    def test_broken_face_and_extra_hint(self):
        for target, source in ((55, "gap"), (0, 54), (0, 55), (55, 54)):
            self.assertEqual(step(deepcopy(self.states[228]), altered(target, source)), WAIT)

    def test_official_clock_and_fallback(self):
        player = deepcopy(self.states[228])
        reader = player.unfamiliar.discs
        self.assertEqual(reader.read_frame, 220)
        self.assertEqual(reader.side, "black")
        image = agent.game_thumbnail(packets[232].image, 512)
        self.assertIsNone(disc_board.read_board(image, reader.reading[1]))
        position, grid = reader.marked_reply(image, 232, (640, 400))
        self.assertEqual(grid, reader.reading[1])
        self.assertEqual(tuple(n.bit_count() for n in position[0]), (1, 25))
        self.assertEqual(disc_board.legal(*position[0]).bit_count(), 8)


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
    judge = run_path(str(Path(__file__).with_name("whole.py")))
    moves = run_path(str(args.study.parent / "disc-placement/assess.py"))["moves"]
    step = camera["step"]
    packets, actions, match = history()
    result = unittest.main(argv=["marked"], exit=False, verbosity=2).result
    if not result.wasSuccessful() or result.skipped:
        raise SystemExit(1)
    files = {key: digest(args.modules / key) for key in ("agent.py", "disc_board.py")}
    reply = step(deepcopy(MarkedReply.states[228]), packets[232])
    with args.output.open("x") as out:
        print(json.dumps(dict(modules=files, tests=result.testsRun, successful=True, original=ORIGINAL,
                              matched=57, frame=232, reply=reply, legal=match["legal"]["B"]),
                         indent=2), file=out)
