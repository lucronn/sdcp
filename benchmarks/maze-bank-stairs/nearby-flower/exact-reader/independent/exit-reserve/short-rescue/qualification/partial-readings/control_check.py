"""Check that the navigator detects an altered expected answer on the recovered turn."""
import argparse
import json
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory

REPLAY = run_path(str(Path(__file__).with_name("replay.py")))["replay"]


def check(book, run, kit):
    cut = json.loads(Path(__file__).with_name("old-prefix.json").read_bytes())["frame"]
    with TemporaryDirectory() as folder:
        root = Path(folder)
        (root / "opening").symlink_to((run / "opening").resolve(), target_is_directory=True)
        with (run / "turns.jsonl").open() as original, (root / "turns.jsonl").open("w") as modified:
            for row in map(json.loads, original):
                if row["frame"] > cut:
                    break
                if row["frame"] == cut:
                    assert "maze_scene" in row and (row["tool"], row["params"]) == ("skip", {})
                    row["tool"], row["params"] = "press_key", {"key": "ArrowLeft"}
                modified.write(json.dumps(row) + "\n")
        result = REPLAY(book, root, kit, cut, runtime=run / "notebook")
    assert result["status"] == "different_action" and result["frame"] == cut
    assert result["matching_turns"] == cut // 4 - 1 and result["partial_readings_used"] == 1
    assert result["recorded"] == ["press_key", {"key": "ArrowLeft"}] and result["replayed"] == ["skip", {}]
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("book", "run", "kit"):
        parser.add_argument(name, type=Path)
    print(json.dumps(check(**vars(parser.parse_args())), indent=2))
