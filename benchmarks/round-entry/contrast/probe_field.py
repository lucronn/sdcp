"""Replay the first reveal, then compare the tile classifier with the digit reader."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import sys

import numpy as np
from PIL import Image


def first_tile(obs, field):
    grid = field.grid
    with Image.open(BytesIO(obs.image)) as original:
        picture = original.convert("RGB")
    tile = next(grid.tiles(np.asarray(picture.convert("L"), dtype=np.int16)))
    h, w = tile.shape
    x, y = grid.xs[0], grid.ys[0]
    padx, pady = max(2, w // 10), max(2, h // 10)
    face = picture.crop((x + padx, y + pady, x + w - padx, y + h - pady))
    return dict(frame=obs.frame, pending=field.pending, raised=bool(minefield.raised(tile, grid.separated)),
                center_gray=int(np.median(tile[h//4:3*h//4, w//4:3*w//4])),
                classified=field.board[0] if field.board is not None else None,
                digit=agent.slide_number(face, 3))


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
    player = agent.Agent()
    observations = []
    for row in turns:
        obs = packet("field", row["frame"], "trial")
        assert sha256(obs.image).hexdigest() == row["image_sha256"]
        reply = player.step(obs, tools(obs.info["width"], obs.info["height"]))
        assert (reply.tool, reply.params) == (row["tool"], row["params"])
        if obs.frame in (16, 20, 24, 28, 32, 596):
            observations.append(first_tile(obs, player.unfamiliar.minefield))
    final = observations[-1]
    assert final["pending"] == 0 and final["raised"] and final["classified"] == minefield.COVERED
    assert final["digit"] == 1
    field = player.unfamiliar.minefield
    assert len(field.board) == 110 and set(field.board) == {minefield.COVERED}
    corrected = (final["digit"], *field.board[1:])
    safe, mines = minefield.forced_squares(corrected, field.grid.width, set())
    assert not safe and not mines
    return dict(notebook=book["notebook"], matching_actions=len(turns), observations=observations,
                stable_samples=len(turns[7:]), forced_safe=len(safe), forced_mines=len(mines))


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
