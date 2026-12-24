"""Replay the known bar through the frozen notebook and record its intended column."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from audit import Episode, read


def run(book, role):
    digest = read(HERE / "notebooks.json")[role]
    assert sha256(book.read_bytes()).hexdigest() == digest
    folder = HERE if role == "revised" else HERE.parent
    ep = Episode(folder / ("a-" + role), digest, seconds=60)
    results = {}
    checked = []
    with TemporaryDirectory() as temp:
        for cell in json.loads(book.read_bytes())["cells"]:
            lines = cell["source"]
            if lines and lines[0].startswith("%%writefile "):
                name = lines[0].split()[1]
                assert Path(name).name == name and name.endswith(".py")
                (Path(temp) / name).write_text("".join(lines[1:]))
        sys.path.insert(0, temp)
        import agent
        import falling_blocks

        planner = falling_blocks.placement
        contestant = agent.UnfamiliarGame()

        def traced(piece, *args, **kwargs):
            plan = planner(piece, *args, **kwargs)
            if 112 <= frame <= 164 and plan:
                turns, target = plan
                results[frame] = {
                    "rotations": turns,
                    "left_column": min(x for x, y in piece) + 1,
                    "target_column": target + 1,
                }
            return plan

        with patch.object(falling_blocks, "placement", traced):
            for row, packet in zip(ep.rows, ep.packets, strict=True):
                frame = row["frame"]
                if frame > 164:
                    break
                obs = SimpleNamespace(
                    frame=frame,
                    elapsed_s=packet["seconds"],
                    info=ep.packets[0]["info"],
                    held=packet["held"],
                    image=ep.images[packet["image"]],
                    last_action=row["previous"],
                    frames=[(t, ep.images[k]) for t, k in packet["recent"]],
                )
                assert contestant.decide(obs) == (row["tool"], row["params"])
                checked.append(frame)
    assert checked == list(range(4, 165, 4))
    assert all(results[f]["target_column"] == 5 for f in (120, 124, 128, 132))
    return {
        "notebook": digest,
        "matching_original_replies": len(checked),
        "decisions": results,
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("notebook", type=Path)
    cli.add_argument("role", choices=("release", "candidate", "revised"))
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    data = json.dumps(run(args.notebook, args.role), indent=2)
    if args.check:
        assert json.loads(data) == read(HERE / "planned-columns.json")[args.role]
    else:
        print(data)
