"""Score the five canvas games from their original photos and action receipts."""
import json
from pathlib import Path
import sys

from verify import inspect, pauses

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "four-in-a-row/changed-disc-samples/board-region"))
from grade import common, index, review


def collect(root):
    output = {"games": {}, "comparisons": {}}
    traces = {}
    for name in ("clean-earlier", "clean-revised", "pause-first", "pause-reversed", "pause-earlier"):
        game = root / name
        result = inspect(game)
        judged = review(game, "transfer")
        assert judged["notebook"] == result["notebook"] and not judged["unresolved"]
        assert judged["confirmed_clicks"] == judged["player_drops"] == 8
        assert judged["outcome"] == "player win"
        result["visible_outcome"] = {field: judged[field] for field in
                                     ("outcome", "terminal_frame", "confirmed_clicks", "winning_cells")}
        if name.startswith("pause"):
            frames = (452, 332) if name == "pause-reversed" else (332, 452)
            pauses(result, *frames, require_clocks=name != "pause-earlier")
        traces[name] = index(game)
        output["games"][name] = result
    assert len({r["seed"] for r in output["games"].values()}) == 1
    assert len({r["notebook"] for r in output["games"].values()}) == 1
    for earlier, revised in [("clean-earlier", "clean-revised"), ("pause-earlier", "pause-first"),
                             ("pause-first", "pause-reversed")]:
        output["comparisons"][earlier + "_vs_" + revised] = {
            field: common(traces[earlier][n], traces[revised][n])
            for n, field in enumerate(("photos", "controls"))
        }
    return output


if __name__ == "__main__":
    print(json.dumps(collect(Path(sys.argv[1])), indent=2))
