"""Run the frozen entrant on every unchanged public observation of the reference wide game."""

from argparse import ArgumentParser
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_bytes())


def replay(folder, source, kit, *, timing=False, timing_study=None):
    timing = timing or timing_study is not None
    study = HERE / (timing_study or "fast") if timing else HERE
    pins = read(study / "builds.json")
    reference = "release" if timing else "toolbar"
    with TemporaryDirectory() as temp:
        book = Path(temp) / "entry.ipynb"
        subprocess.run([sys.executable, source / "build_submission.py", book], check=True)
        assert sha256(book.read_bytes()).hexdigest() == pins["trial"]["notebook"]
    receipt = read(folder / "practice.json")
    assert receipt["notebook_sha256"] == pins[reference]["notebook"]
    sys.path[:0] = [str(source), str(kit)]
    from agent import Agent
    from gga.protocol import Observation, tools

    rows = read(folder / "pictures.json")
    turns = [json.loads(line) for line in (folder / "turns.jsonl").read_bytes().splitlines()]
    brief = rows[0]["info"]
    assert not {"game_id", "genre", "title"}.intersection(brief)
    catalog = tools(brief["width"], brief["height"])
    player = Agent()

    @lru_cache(maxsize=128)
    def jpeg(key):
        data = (folder / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(data).hexdigest() == key
        return data

    frame_ids = set()
    matches = 0
    for packet, turn in zip(rows, turns, strict=True):
        assert packet["image"] == turn["image_sha256"] and packet["frame"] == turn["frame"]
        obs = Observation(
            image=jpeg(packet["image"]),
            elapsed_s=packet["seconds"],
            frame=packet["frame"],
            frames=[(t, jpeg(k)) for t, k in packet["recent"]],
            held=packet["held"],
            last_action=turn["previous"],
            info={
                **brief,
                **(packet.get("info") or {}),
                "remaining_s": round(60 - packet["seconds"], 5),
            },
        )
        action = player.step(obs, catalog)
        assert (action.tool, action.params) == (turn["tool"], turn["params"]), turn["frame"]
        matches += 1
        frame_ids.update(t for t, _ in packet["recent"])
    assert matches == receipt["steps"] and len(frame_ids) == 4 * matches
    if not timing:
        assert matches == 299
    return dict(
        notebook=pins["trial"]["notebook"],
        reference=pins[reference]["notebook"],
        matching_decisions=matches,
        original_recent_frames=len(frame_ids),
        clicks=sum(t["tool"] == "click" for t in turns),
    )


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for arg in ("folder", "source", "kit", "output"):
        cli.add_argument(arg, type=Path)
    cli.add_argument("--timing", action="store_true")
    cli.add_argument("--timing-study", choices=("fast", "dispatch"))
    a = cli.parse_args()
    result = replay(
        a.folder.resolve(),
        a.source.resolve(),
        a.kit.resolve(),
        timing=a.timing,
        timing_study=a.timing_study,
    )
    a.output.write_text(json.dumps(result, indent=2) + "\n")
    print(result)
