"""Replay the same original plain-board pictures and receipts through one frozen module."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
import tarfile
from types import SimpleNamespace
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
PLAIN = HERE.parents[1] / "falling-blocks/placement/trial-original.tar.xz"


def replay(player):
    sys.path.insert(0, str(player.resolve()))
    from falling_blocks import BlockPlayer

    with tarfile.open(PLAIN) as archive:
        rows = [json.loads(line) for line in archive.extractfile("turns.jsonl")]
        packets = json.load(archive.extractfile("pictures.json"))
        images = {
            m.name[9:-4]: archive.extractfile(m).read()
            for m in archive
            if m.name.startswith("pictures/") and m.isfile()
        }
    assert all(sha256(data).hexdigest() == key for key, data in images.items())
    player_agent = BlockPlayer(("ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown"))
    actions = []
    for r, p in zip(rows, packets, strict=True):
        assert p["frame"] == r["frame"] and p["image"] == r["image_sha256"]
        obs = SimpleNamespace(
            image=images[p["image"]],
            elapsed_s=p["seconds"],
            frame=p["frame"],
            last_action=r["previous"],
            info={"grid_frames": r["grid_frames"]},
            held=p["held"],
        )
        actions.append(player_agent.decide(obs))
    return dict(
        module_sha256=sha256((player / "falling_blocks.py").read_bytes()).hexdigest(),
        archive_sha256=sha256(PLAIN.read_bytes()).hexdigest(),
        decisions=len(actions),
        controls_sha256=sha256(
            json.dumps(actions, separators=(",", ":")).encode()
        ).hexdigest(),
        tools=dict(Counter(act for act, args in actions)),
    )


def check_notebook(notebook, role):
    expected = json.loads((HERE / "plain-board.json").read_bytes())[role]
    book = json.loads(notebook.read_bytes())
    with TemporaryDirectory() as scratch:
        player = Path(scratch)
        for module in ("growing_trail.py", "falling_blocks.py"):
            (cell,) = (
                cell
                for cell in book["cells"]
                if cell["source"]
                and cell["source"][0] == "%%writefile " + module + "\n"
            )
            (player / module).write_text("".join(cell["source"][1:]))
        result = replay(player)
    if result != expected:
        raise ValueError(
            "Plain-board controls or input source differ from the published replay"
        )
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("path", type=Path)
    cli.add_argument(
        "--notebook-role", choices=("start-only", "court", "recovery", "pitch", "fit")
    )
    args = cli.parse_args()
    result = (
        check_notebook(args.path, args.notebook_role)
        if args.notebook_role
        else replay(args.path)
    )
    print(json.dumps(result, indent=2))
