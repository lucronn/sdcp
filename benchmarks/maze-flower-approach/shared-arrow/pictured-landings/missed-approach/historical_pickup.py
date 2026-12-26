"""Check the closing rule on the exact recorded inputs of the historical successful chase."""

import json
import subprocess
import sys
from argparse import ArgumentParser
from hashlib import file_digest, sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
STUDY = HERE.parents[3] / "maze-control-clock/last-stairs/current-notebook/flower-then-stairs"


def replay(archive, source, kit):
    sys.path[:0] = [str(source), str(kit)]
    import agent

    historical = json.loads((STUDY / "october-control.json").read_bytes())
    with archive.open("rb") as handle:
        assert file_digest(handle, "sha256").hexdigest() == historical["archive_sha256"]
    identity = sha256(Path(agent.__file__).read_bytes()).hexdigest()
    assert identity == json.loads((HERE / "package.json").read_bytes())["agent"]
    calls = {
        round((120 - c["remaining_s"]) * 20): c for c in historical["decisions"]["final_rule_calls"]
    }
    result = []
    with TemporaryDirectory() as tmp:
        subprocess.run(["tar", "--zstd", "-xf", archive, "-C", tmp, historical["camera"]], check=True)
        folder = Path(tmp) / historical["camera"]
        rows = [json.loads(s) for s in (folder / "turns.jsonl").read_text().splitlines()]
        closing = [r for r in rows if r["seconds"] >= 115]
        assert [r["frame"] for r in closing] == list(range(2300, 2400, 4))
        chase = agent.LateFlowerWalk()
        for row in closing:
            frame = row["frame"]
            raw = (folder / "decision-pictures" / (row["image_sha256"] + ".jpg")).read_bytes()
            assert sha256(raw).hexdigest() == row["image_sha256"]
            board, hud = agent.dungeon_scene(raw)
            assert hud == row["hud"] and board.count("@") == board.count(">") == 1
            info = {
                "width": 1600,
                "height": 1000,
                "grid_frames": 4,
                "fps": 20,
                "remaining_s": 120 - row["seconds"],
            }
            chase.observe(
                SimpleNamespace(frame=frame, info=info, last_action=row["previous"]), board, hud
            )
            if frame in calls:
                c = calls[frame]
                assert (c["floor"], c["nutrients"], c["charge"]) == (
                    hud["floor"],
                    hud["nutrients"],
                    hud["battery"],
                )
                key = agent.deadline_stair_step(
                    info, board, board.index("@"), board.index(">"), hud, c["proposed"], chase
                )
                assert key == c["chosen"] == row["params"]["key"]
                result.append(
                    dict(frame=frame, seconds=row["seconds"], jpeg=row["image_sha256"], key=key, **hud)
                )
            chase.sent(SimpleNamespace(tool=row["tool"], params=row["params"]))
    assert len(result) == len(calls)
    return {
        "scope": "Isolated closing rule on historical proposals and actual action receipts",
        "agent": identity,
        "archive": archive.name,
        "sha256": historical["archive_sha256"],
        "closing_pictures": len(closing),
        "matched_calls": len(result),
        "calls": result,
    }


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for name in ("archive", "installed", "kit", "output"):
        p.add_argument(name, type=Path)
    a = p.parse_args()
    result = replay(a.archive.resolve(), a.installed.resolve(), a.kit.resolve())
    a.output.write_text(json.dumps(result, indent=2) + "\n")
    print(result["matched_calls"], "closing calls matched")
