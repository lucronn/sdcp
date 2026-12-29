"""Replay the verified first match until the first new action and perturb its evidence."""
from argparse import ArgumentParser
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import sys
import unittest

from PIL import Image


ORIGINAL = "91fcad684f1686a8ac418e83dcb8a3a143baa98a38562ef709d58b892cf3d371"
WAIT = "skip", {}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def history():
    assert digest(args.lab / "results.json") == ORIGINAL
    report = json.loads((args.lab / "results.json").read_bytes())
    record = report["games"]["columns"]["players"]["trial"]
    folder = args.lab / "pairs/columns-trial"
    for name in ("pictures.json", "camera-requests.jsonl", "turns.jsonl"):
        assert digest(folder / name) == record["evidence"][name]
    rows = (folder / "turns.jsonl").read_bytes().splitlines()
    packets, actions = {}, {}
    for frame in range(4, 217, 4):
        obs = camera["packet"]("columns", frame, "trial")
        turn = json.loads(rows[frame // 4 - 1])
        assert turn["frame"] == frame and turn["previous"] == obs.last_action
        assert turn["image_sha256"] == sha256(obs.image).hexdigest()
        packets[frame] = obs
        actions[frame] = turn["tool"], turn["params"]
    return packets, actions


def through(end, rule=None):
    player = agent.Agent()
    for frame in range(4, end + 1, 4):
        obs = deepcopy(packets[frame])
        if rule is not None:
            old = "A new match follows each result."
            assert old in obs.info["controls"]
            obs.info["controls"] = obs.info["controls"].replace(old, rule)
        assert step(player, obs) == actions[frame], (frame, rule)
    return player


def swap_picture(obs, jpeg):
    obs.frames = [(t, jpeg) for t, _ in obs.frames]
    obs.image = jpeg
    return obs


def position(sequence):
    # The sequence uses actual columns in drop order, with the first mover at even turns.
    sides = [0, 0]
    heights = [0] * 7
    requests = []
    for turn, col in enumerate(map(int, sequence)):
        assert not any(map(won, sides)) and heights[col] < 6
        requests.append((col, heights[col]))
        sides[turn % 2] |= 1 << (7 * col + heights[col])
        heights[col] += 1
    return tuple(sides), requests


class Rematches(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before = through(144)
        cls.after = through(192)
        cls.ready = through(200)

    def waiting(self, player, *frames):
        for frame in frames:
            self.assertEqual(step(player, packets[frame]), WAIT, frame)

    def test_first_changed_turn_and_placement_debt(self):
        player = deepcopy(self.ready)
        self.assertEqual(actions[204], WAIT)
        self.assertEqual(step(player, packets[204]), actions[12])
        self.assertEqual(actions[12][0], "click")
        # The reference player waited. Supply a synthetic acknowledgment of the
        # new click, then hold the board empty to check for a second click.
        ack = deepcopy(packets[208])
        original = packets[16]
        ack.last_action = deepcopy(original.last_action)
        for key in ("frame", "run_frame", "received_frame"):
            ack.last_action[key] += 192
        ack.program = deepcopy(original.program)
        for entry in ack.program:
            entry["start_frame"] += 192
            entry["end_frame"] += 192
        ack.held = original.held
        ack.program_left_s = original.program_left_s
        self.assertEqual(step(player, ack), WAIT)
        self.waiting(player, 212, 216)

    def test_manual_silent_and_conflicting_instructions(self):
        for text in ("", "Start a new match manually.", "A new match follows each result if you win.",
                     "A new match follows each result. After a draw, restart manually.",
                     "A new match follows each result. Players alternate as opener."):
            with self.subTest(text=text):
                through(204, text)

    def test_competing_launch_or_wait_blocks_the_first_turn(self):
        for text in ("Click to start a new match.", "A new match follows each result. Wait for the referee."):
            first = deepcopy(packets[4])
            first.info["controls"] = first.info["controls"].replace("A new match follows each result.", text)
            self.assertEqual(step(agent.Agent(), first), WAIT)

    def test_different_rules(self):
        for text in ("The next game starts automatically.", "Another round follows every result.",
                     "After each result, a new match begins automatically."):
            self.assertTrue(automatic_matches(text, ""))
            for warning in ("Players alternate turns as opener.", "One match only.",
                            "Wait for a signal.", "The second match is disabled."):
                self.assertFalse(automatic_matches(text, warning))

    def test_outcomes_do_not_relax_an_initial_condition(self):
        first = deepcopy(packets[4])
        first.info["controls"] = first.info["controls"].replace(
            "A new match follows each result.", "Another round begins after each match.")
        self.assertEqual(step(agent.Agent(), first), actions[4])
        first.info["description"] += " The game starts after the signal."
        self.assertEqual(step(agent.Agent(), first), WAIT)

    def test_no_receipt_or_bad_receipt(self):
        for fault in ("absent", "replaced", "dropped", "refused", "late", "failed", "pointer", "program"):
            player = deepcopy(self.before)
            obs = deepcopy(packets[148])
            if fault == "late":
                obs.last_action["received_frame"] = 149
            elif fault == "failed":
                obs.last_action["ok"] = False
            elif fault == "dropped":
                obs.last_action["dropped"] = [{"code": "input_failed", "tool": "click"}]
            elif fault == "pointer":
                obs.held["pointer"][0] += 50
            elif fault == "program":
                obs.program[0]["x"] += 50
            elif fault != "absent":
                obs.last_action[fault] = True
            if fault != "absent":
                self.assertEqual(step(player, obs), WAIT)
            self.waiting(player, 160, 200, 204, 208)

    def test_clear_without_witnessing_the_finish(self):
        for frame in (40, 144):
            player = through(frame + 4)
            self.waiting(player, 200, 204, 208)

    def test_stale_or_missing_tick(self):
        player = deepcopy(self.after)
        self.waiting(player, 200, 200, 204)
        player = deepcopy(self.after)
        self.waiting(player, 200, 208)
        self.assertEqual(step(player, packets[212]), actions[12])

    def test_each_confirmation_requires_clean_evidence(self):
        for fault in ("held", "busy", "program", "truncated", "receipt", "moving", "occupied", "resized"):
            obs = deepcopy(packets[200])
            if fault == "held":
                obs.held["keys"] = ["Space"]
            elif fault == "busy":
                obs.program_left_s = 0.1
            elif fault == "program":
                obs.program[0]["buttons"] = ["left"]
            elif fault == "truncated":
                obs.frames.pop(0)
            elif fault == "receipt":
                obs.last_action["ok"] = False
            elif fault == "moving":
                obs.frames[0] = obs.frames[0][0], packets[144].image
            elif fault == "occupied":
                swap_picture(obs, packets[144].image)
            elif fault == "resized":
                obs.info["width"] += 100
            player = deepcopy(self.after)
            self.assertEqual(step(player, obs), WAIT, fault)
            self.assertEqual(step(player, packets[204]), WAIT, fault)

    def test_different_grid_or_blank_frame(self):
        with Image.open(BytesIO(packets[200].image)) as source:
            for shift in (8, source.width):
                view = Image.new("RGB", source.size, (59, 122, 108))
                view.paste(source, (shift, 0))
                output = BytesIO()
                view.save(output, "JPEG", quality=95)
                player = deepcopy(self.after)
                for frame in (200, 204, 208):
                    obs = swap_picture(deepcopy(packets[frame]), output.getvalue())
                    self.assertEqual(step(player, obs), WAIT)

    def test_win_loss_and_draw_need_the_requested_disc(self):
        for sequence, outcome in (("3031313", (True, False)), ("03031313", (False, True)),
                                  ("565034000263052656562420434265231144313111", (False, False))):
            last = 1 if len(sequence) % 2 else 2
            before, _ = position(sequence[:-last])
            sides, requests = position(sequence)
            self.assertEqual(tuple(map(won, sides)), outcome)
            self.assertTrue(final_drop(before, requests[-last], *sides))
            self.assertFalse(final_drop(before, requests[0], *sides))
            self.assertFalse(final_drop(before, requests[-last], *before))

    def test_premature_clear_and_extra_discs(self):
        before, _ = position("061625")
        after, placements = position("0616253")
        self.assertFalse(final_drop(before, placements[-1], after[0] | (1 << 28), after[1]))
        self.assertFalse(final_drop(before, placements[-1], after[0], after[1] | (1 << 28)))
        ongoing, moves = position("06162545")
        self.assertFalse(final_drop(before, moves[-2], *ongoing))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("modules", "kit", "study", "lab", "output"):
        cli.add_argument(name, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    import agent
    from column_game import automatic_matches, final_drop, won
    from gga.protocol import Observation, tools, validate

    camera = run_path(str(args.study / "ground/test_board.py"),
                      init_globals=dict(args=args, Observation=Observation, tools=tools, validate=validate))
    step = camera["step"]
    packets, actions = history()
    result = unittest.main(argv=["rematches"], exit=False, verbosity=2).result
    if not result.wasSuccessful() or result.skipped:
        raise SystemExit(1)
    files = {key: digest(args.modules / key) for key in ("column_game.py", "agent.py")}
    with args.output.open("x") as out:
        print(json.dumps(dict(modules=files, tests=result.testsRun, successful=True,
                             original=ORIGINAL, frame=204, opening=actions[12]), indent=2), file=out)
