"""Replay Reef Survey and change only the cell boundaries after the first click."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import sys

import numpy as np
from PIL import Image


def separated_grid(obs, grid):
    """Interpret the final detected edge as the border of the last square."""
    with Image.open(BytesIO(obs.image)) as picture:
        gray = np.asarray(picture.convert("L"), dtype=np.int16)

    def boundaries(edges):
        ticks = edges[:-1]
        step = round(np.median(np.diff(ticks)))
        assert abs(ticks[-1] + step - edges[-1]) <= 2
        return tuple(int(p - 1) for p in (*ticks, ticks[-1] + step))

    candidate = minefield.Grid(boundaries(grid.xs), boundaries(grid.ys), True)
    assert candidate.xs[0] >= 0 and candidate.ys[0] >= 0
    assert candidate.xs[-1] <= gray.shape[1] and candidate.ys[-1] <= gray.shape[0]
    tiles = list(candidate.tiles(gray))
    assert len(tiles) == 80 and all(minefield.raised(tile, True) for tile in tiles)
    return candidate


def replay():
    folder = args.lab / "pairs/field-trial"
    results = json.loads((args.lab / "results.json").read_bytes())
    card = results["games"]["field"]["players"]["trial"]
    book = json.loads((args.modules.parent / "build.json").read_bytes())
    assert card["notebook"] == book["notebook"]
    for name, pin in book["files"].items():
        assert sha256((args.modules / name).read_bytes()).hexdigest() == pin
    for name in ("pictures.json", "camera-requests.jsonl", "turns.jsonl"):
        assert sha256((folder / name).read_bytes()).hexdigest() == card["evidence"][name]
    turns = [json.loads(line) for line in (folder / "turns.jsonl").read_bytes().splitlines()]
    assert len(turns) == 149 and len({r["image_sha256"] for r in turns[7:]}) == 1
    recorded = agent.Agent()
    probe = agent.Agent()
    proposal = None
    for row in turns:
        obs = packet("field", row["frame"], "trial")
        assert sha256(obs.image).hexdigest() == row["image_sha256"]
        available = tools(obs.info["width"], obs.info["height"])
        actual = recorded.step(obs, available)
        assert (actual.tool, actual.params) == (row["tool"], row["params"])
        if proposal is not None:
            continue
        trial = probe.step(obs, available)
        if obs.frame == 16:
            field = probe.unfamiliar.minefield
            assert trial.tool == "click" and not field.grid.separated
            field.grid = separated_grid(obs, field.grid)
        if (trial.tool, trial.params) != (actual.tool, actual.params):
            assert obs.frame == 28 and trial.tool == "click" and actual.tool == "skip"
            board = field.board
            safe, mines = minefield.forced_squares(board, field.grid.width, set())
            assert safe == {22} and not mines
            proposal = dict(frame=obs.frame, click=trial.params, width=field.grid.width,
                            clues={str(i): n for i, n in enumerate(board) if n != minefield.COVERED},
                            forced_safe=sorted(safe))

    original = recorded.unfamiliar.minefield
    assert original.pending == 0 and original.board.count(minefield.COVERED) == 80
    assert proposal is not None
    return dict(notebook=book["notebook"], matching_actions=len(turns), covered=80, proposal=proposal)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("modules", "kit", "lab"):
        cli.add_argument(name, type=lambda value: Path(value).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    import agent
    import minefield
    from gga.protocol import Observation, tools

    packet = run_path(str(Path(__file__).resolve().parents[1] / "ground/test_board.py"),
                      init_globals=dict(args=args, Observation=Observation))["packet"]
    print(json.dumps(replay(), indent=2))
