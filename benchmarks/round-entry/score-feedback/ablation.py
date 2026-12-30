"""On the original JUMP ON camera, remove only the points supplied to rhythm selection."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch


def follow(judge, folder, card):
    from agent import Agent
    from gga.protocol import Observation, ToolSpec

    player = Agent()
    moves = []
    for row, _, packet, catalog, _ in judge.camera(folder, card["steps"], judge.serialize):
        action = player.step(Observation(**packet), [ToolSpec(**item) for item in catalog])
        assert not action.meta.get("error")
        if (action.tool, action.params) != (row["tool"], row["params"]):
            return dict(matched=len(moves), change=row["frame"], expected=[row["tool"], row["params"]],
                        actual=[action.tool, action.params])
        moves.append(row["frame"])
    assert moves == list(range(4, 1197, 4))
    return dict(matched=len(moves), change=None)


def check(args):
    import agent
    from evidence import Recordings
    from panel import digest, read
    from rematch import PREVIOUS
    from regrade import Judge, prefix

    judge = Judge(args.benchmarks, args.kit, args.cache)
    study = args.benchmarks / "round-entry/one-key"
    assert digest(study / "registration.json") == PREVIOUS
    game = "jumpon"
    case = read(study / "registration.json")["games"][game]
    old = study / "games" / game
    new = args.rematch / game
    baseline = read(old / "result.json")
    current = read(new / "result.json")
    snapshot = read(new / "capture.json")
    assert current["previous"] == digest(old / "result.json")
    assert current["capture"] == digest(new / "capture.json")
    assert digest(old / "pictures.tar.xz") == baseline["archive"]["sha256"]
    assert digest(new / "pictures.tar.xz") == snapshot["archive"]["sha256"]
    assert digest(Path(agent.__file__)) == current["player"]["agent"]
    assert all(digest(args.modules / name) == pin for name, pin in snapshot["player"]["modules"].items())
    archive = Recordings(args.benchmarks)
    decisions = []
    original = agent.OneKeyTiming.choose

    def motion_only(self):
        # Leave perception, timings and retry detection in place. With all
        # point totals tied, the real selection routine compares active time.
        with patch.object(self, "scores", {}):
            decision = original(self)
        decisions.append(dict(confirmed=self.count, motion=list(decision), with_points=list(original(self))))
        return decision

    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        archive.restore(old / "pictures.tar.xz", case["order"], root)
        archive.restore(new / "pictures.tar.xz", ["r29"], root)
        players = read(study / "freeze.json")["players"]
        before = judge.measure(root / "r28", case, "r28", players["r28"])
        after = judge.measure(root / "r29", case, "r29", snapshot["player"])
        assert before[0] == baseline["players"]["r28"] and after[0] == current["player"]
        same = prefix(before, after)
        enabled = follow(judge, root / "r28", before[0])
        with patch.object(agent.OneKeyTiming, "choose", motion_only):
            disabled = follow(judge, root / "r28", before[0])
        actual = follow(judge, root / "r29", after[0])
        assert disabled["matched"] == actual["matched"] == 299
        assert enabled["change"] == same["first_difference"] and enabled["change"] is not None
        first = enabled["matched"]
        assert enabled["actual"] == after[2][first]
        assert before[1][:same["matched_pictures"]] == after[1][:same["matched_pictures"]]
        changed = next(row for row in decisions if row["motion"] != row["with_points"])
        return dict(previous=digest(old / "result.json"), rematch=digest(new / "result.json"),
                    agent=current["player"]["agent"], prefix=same, first_choice_change=changed,
                    enabled_on_old=enabled, disabled_on_old=disabled, enabled_on_new=actual)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("benchmarks", "kit", "cache", "modules", "rematch"):
        cli.add_argument(name, type=lambda path: Path(path).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit), str(Path(__file__).resolve().parent),
                    str(args.benchmarks / "round-entry/one-key")]
    print(json.dumps(check(args), indent=2))
