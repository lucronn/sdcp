"""Exercise the new reading and the previous stall on the certified SDK recording."""
from argparse import ArgumentParser
from copy import deepcopy
import ctypes
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
import unittest

import numpy as np
from PIL import Image, ImageDraw


ORIGINAL = "91245bce377d33041d50f6d460b072572561239b8258cb5c27d9f147f8c22e6e"
WAIT = "skip", {}
BACKGROUND = (35, 142, 94)
MARKER = (238, 105, 25)
FACES = {"B": (31, 34, 45), "W": (247, 246, 238)}
TINT = {"B": (66, 23, 4), "W": (166, 214, 242)}


def masks(position, order="BW"):
    return tuple(sum(1 << i for i, piece in enumerate(position) if piece == color) for color in order)


def sample_board(owner, pitch=32, marker_radius=None):
    """One legal placement, with precise control of each sampled pixel."""
    order = ("BW", "WB")[owner]
    start = judge["START"]
    target, position = next(iter(moves(start, order[0]).items()))
    size = pitch * 8
    image = Image.new("RGB", (size, size), BACKGROUND)
    draw = ImageDraw.Draw(image)
    for i, piece in enumerate(position):
        if piece == ".":
            continue
        row, col = divmod(i, 8)
        x, y = int((col + .5) * pitch), int((row + .5) * pitch)
        r = round(.39 * pitch)
        draw.ellipse((x-r, y-r, x+r, y+r), fill=FACES[piece])
        if i == target:
            r = marker_radius or round(.145 * pitch)
            draw.ellipse((x-r, y-r, x+r, y+r), fill=MARKER)

    row, col = divmod(target, 8)

    def pixel(dx, dy):
        return int((row + .5 + dy) * pitch), int((col + .5 + dx) * pitch)

    def read(rgb):
        if marker_radius is not None:
            return disc_board.read_cells(rgb, (0, 0, size, size))
        return disc_board.read_cells(rgb, (0, 0, size, size), reply=(masks(start, order), owner, 1-owner))

    rgb = np.array(image, dtype=np.int16)
    assert read(rgb) == masks(position)
    rgb[pixel(.24, 0)] = TINT[order[0]]
    return rgb, pixel, read, masks(position)


class Samples(unittest.TestCase):
    def test_smaller_dot_uses_ordinary_reading(self):
        for side in range(2):
            rgb, _, read, expected = sample_board(side, 43, marker_radius=5)
            self.assertEqual(read(rgb), expected)

    def test_both_sides_and_smallest_supported_grid(self):
        for side in range(2):
            for size in (29, 32, 43):
                rgb, _, read, expected = sample_board(side, size)
                self.assertEqual(read(rgb), expected, (side, size))

    def test_too_close_to_distinguish_samples(self):
        for side in range(2):
            rgb, _, read, _ = sample_board(side, 28)
            self.assertIsNone(read(rgb))

    def test_conflicting_or_absent_piece(self):
        for side in range(2):
            rgb, pixel, read, _ = sample_board(side)
            for replacement in (BACKGROUND, MARKER, FACES["WB"[side]]):
                rgb[pixel(.24, 0)] = replacement
                self.assertIsNone(read(rgb))

    def test_each_new_pixel_is_required(self):
        for side in range(2):
            rgb, pixel, read, _ = sample_board(side)
            points = {pixel(x * a, y * b) for a, b in ((.27, .11), (.11, .27))
                      for x in (-1, 1) for y in (-1, 1)}
            self.assertEqual(len(points), 8)
            for point in points:
                broken = rgb.copy()
                broken[point] = BACKGROUND
                self.assertIsNone(read(broken), point)

    def test_second_weak_sample(self):
        for side in range(2):
            rgb, pixel, read, _ = sample_board(side)
            rgb[pixel(-.29, 0)] = TINT["BW"[side]]
            self.assertIsNone(read(rgb))

    def test_missing_flip(self):
        for side in range(2):
            rgb, _, read, _ = sample_board(side)
            target = next(iter(moves(judge["START"], "BW"[side]).values()))
            flip = next(i for i, piece in enumerate(judge["START"]) if piece == "WB"[side] and piece != target[i])
            row, col = divmod(flip, 8)
            x, y = col * 32 + 16, row * 32 + 16
            rgb[y-8:y+9, x-8:x+9] = FACES["WB"[side]]
            self.assertIsNone(read(rgb))


class Recording(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        player = agent.Agent()
        cls.states = {}
        for frame in range(4, 357, 4):
            assert step(player, deepcopy(packets[frame])) == actions[frame], frame
            if frame in (340, 344, 348, 356):
                cls.states[frame] = deepcopy(player)

    def test_wait_then_play_only_after_opponent(self):
        self.assertTrue(moves(game["history"][-2]["position"], "W"))
        for frame in (348, 356):
            discs = self.states[frame].unfamiliar.discs
            self.assertEqual(discs.reading[0], masks(game["history"][-2]["position"]))
            self.assertEqual(discs.confirmed_click, 340)
        player = deepcopy(self.states[356])
        self.assertEqual(actions[360], WAIT)
        tool, point = step(player, packets[360])
        self.assertEqual(tool, "click")
        choice = judge["square"](point)
        self.assertIn(choice, moves(game["history"][-1]["position"], "B"))
        self.assertEqual(player.unfamiliar.discs.reading[0], masks(game["history"][-1]["position"]))
        self.assertEqual(step(player, packets[360]), WAIT)

    def test_refused_or_missing_acknowledgement(self):
        for change in ({"ok": False}, {"tool": "skip"}, {"received_frame": 331}, {"error": "late"}):
            player = deepcopy(self.states[340])
            packet = deepcopy(packets[344])
            packet.last_action.update(change)
            self.assertEqual(step(player, packet), WAIT)
            self.assertEqual(step(player, packets[348]), WAIT)
            self.assertEqual(step(player, packets[360]), WAIT)
        player = deepcopy(self.states[340])
        self.assertEqual(step(player, packets[348]), WAIT)
        self.assertEqual(step(player, packets[360]), WAIT)

    def test_changed_view_or_stale_receipt(self):
        for problem in ("size", "stale", "wrong_flip"):
            player = deepcopy(self.states[344])
            discs = player.unfamiliar.discs
            packet = deepcopy(packets[348])
            if problem == "size":
                packet.info["width"] += 8
            elif problem == "stale":
                discs.confirmed_click = 332
            else:
                black, white = discs.expected
                discs.expected = (black ^ 1, white | 1)
            self.assertEqual(step(player, packet), WAIT)
            self.assertIsNone(discs.reading)
            self.assertEqual(step(player, packets[360]), WAIT)


def history():
    report = (args.lab / "results.json").read_bytes()
    assert sha256(report).hexdigest() == ORIGINAL
    pair = json.loads(report)
    folder = args.lab / "pairs/discs-trial"
    board = judge["judge"](folder, pair["players"]["trial"], moves)
    assert board == pair["boards"]["trial"] and board["placements"] == 18
    assert board["last_change"] == 360 and len(board["legal"]["B"]) == 12
    rows = list(map(json.loads, (folder / "turns.jsonl").read_bytes().splitlines()))
    packets, actions = {}, {}
    for frame in range(4, 361, 4):
        obs = camera["packet"]("discs", frame, "trial")
        row = rows[frame // 4 - 1]
        assert row["frame"] == frame and obs.last_action == row["previous"]
        assert sha256(obs.image).hexdigest() == row["image_sha256"]
        packets[frame], actions[frame] = obs, (row["tool"], row["params"])
    return board, packets, actions


def search_record(player, reply):
    """Ask the packaged search for its counters on the player's recorded board."""
    position = game["history"][-1]["position"]
    black, white = player.unfamiliar.discs.reading[0]
    assert (black, white) == masks(position)
    depth, nodes = ctypes.c_int(), ctypes.c_uint()
    budget = disc_board.NODE_BUDGET
    chosen = disc_board.native_chooser()(black, white, budget, ctypes.byref(depth), ctypes.byref(nodes))
    index = judge["square"](reply[1])
    assert chosen == 1 << index
    after = moves(position, "B")[index]
    assert player.unfamiliar.discs.expected == masks(after)
    flips = [judge["name"](i) for i, piece in enumerate(position) if i != index and piece != after[i]]
    return dict(budget=budget, nodes=nodes.value, completed_depth=depth.value,
                square=judge["name"](index), flips=flips, position=after)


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
    judge = run_path(str(args.study / "marked/whole.py"))
    moves = run_path(str(args.study.parent / "disc-placement/assess.py"))["moves"]
    step = camera["step"]
    game, packets, actions = history()
    result = unittest.main(argv=["samples"], exit=False, verbosity=2).result
    if not result.wasSuccessful() or result.skipped:
        raise SystemExit(1)
    pins = {key: sha256((args.modules / key).read_bytes()).hexdigest() for key in ("agent.py", "disc_board.py")}
    player = deepcopy(Recording.states[356])
    reply = step(player, packets[360])
    search = search_record(player, reply)
    with args.output.open("x") as output:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, successful=True, original=ORIGINAL,
                              matched=89, frame=360, reply=reply, legal=game["legal"]["B"], search=search),
                         indent=2), file=output)
