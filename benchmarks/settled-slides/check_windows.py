"""Replay independent short windows around the two formerly wasted presses."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
from unittest.mock import patch


def replay(game, start, agent, Observation, tools, validate):
    player = agent.Agent()
    shots = json.loads((game / "pictures.json").read_bytes())
    calls = list(map(json.loads, (game / "camera-requests.jsonl").read_bytes().splitlines()))
    turns = list(map(json.loads, (game / "turns.jsonl").read_bytes().splitlines()))
    results = []
    for frame in range(start, start + 9, 4):
        i = frame // 4 - 1
        shot, call, turn = shots[i], calls[i], turns[i]
        assert shot["frame"] == call["frame"] == turn["frame"] == frame
        fields = call["fields"]
        if not results:
            fields["last_action"] = {}
        recent = []
        for seconds, pin in shot["recent"]:
            raw = (game / "pictures" / (pin + ".jpg")).read_bytes()
            assert sha256(raw).hexdigest() == pin
            recent.append((seconds, raw))
        obs = Observation(image=recent[-1][1], frames=recent, frame=frame, elapsed_s=frame/20,
                          held=shot["held"], **fields)
        size = fields["info"]["width"], fields["info"]["height"]
        action = player.step(obs, tools(*size))
        validate(action.tool, action.params, *size)
        results.append((frame, action.tool, action.params))
        if frame == start + 8:
            assert turn["tool"] == "press_key" and turn["params"] == {"key": "l"}
        else:
            assert (turn["tool"], turn["params"]) == (action.tool, action.params)
    assert results[-1][1] == "skip", results
    return results


def check(agent, Observation):
    board = (1,) + (0,) * 15
    moved = agent.slide_move(board, 0)[0]
    children = agent.possible_merge_spawns(moved)
    assert len(children) == 30
    for choices, expected in (([1]*15 + [2]*15, None), ([0]*29 + [2], None),
                              ([1]*16 + [2]*14, (1, children)), ([1]*29 + [None], None)):
        with patch.object(agent, "merge_direction", side_effect=choices):
            assert agent.majority_merge_turn(board, 0) == expected

    puzzle = agent.SlidingPuzzle(("l", "j", "h", "k"))
    obs = Observation(image=b"", elapsed_s=0.)
    intermediate = (0, 1) + (0,) * 14
    with patch.object(agent, "slide_direction", return_value=0), \
            patch.object(puzzle, "observed_board", side_effect=[board, intermediate, children[0], board, board]):
        assert puzzle.decide(None, 0., obs)[0] == "press_key"
        assert puzzle.decide(None, .2, obs)[0] == "skip"
        assert puzzle.decide(None, .4, obs)[0] == "press_key"
        assert puzzle.decide(None, .8, obs)[0] == "skip"
        assert puzzle.decide(None, 1.2, obs)[0] == "press_key"
    assert agent.SlidingPuzzle(puzzle.keys).expected is None


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Replay requires Python assertions")
    cli = ArgumentParser(description=__doc__)
    for name in ("installed", "kit", "game"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    sys.path[:0] = [str(args.installed.resolve()), str(args.kit.resolve())]
    import agent
    from gga.protocol import Observation, tools, validate
    check(agent, Observation)
    for first in (184, 536):
        print(replay(args.game, first, agent, Observation, tools, validate))
