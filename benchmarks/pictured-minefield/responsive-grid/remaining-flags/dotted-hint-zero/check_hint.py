"""Reconcile each input with the next pictured board, independently of the entrant."""
import argparse
import json
from pathlib import Path
import sys
import tarfile

STUDY = Path(__file__).resolve().parent
FLAGS = STUDY.parent
sys.path.insert(0, str(FLAGS))
from results import score_actions, study_headings
from referee import read
sys.path.insert(0, str(FLAGS / "unchanged-squares"))
from outcomes import references


def scan(captures, case, study=STUDY):
    config = json.loads((study / "practice.json").read_bytes())
    builds = json.loads((study / "builds.json").read_bytes())
    viewport, day, salt = config["cases"][case]
    rows, streams = {}, {}
    for role in ("release", "trial"):
        folder = captures / case / role
        host = json.loads((folder / "host.json").read_bytes())
        assert (host["case"], host["role"], host["notebook"]) == (case, role, builds[role]["notebook"])
        score = read(folder, extra_headings=[*study_headings(), *references(study)])
        practice, moves, frames = score_actions(
            folder, dict(last_scored_frame=score["scored_at_frame"], headings=score["headings"])
        )
        assert (practice["practice_date"], practice["practice_seed_salt"]) == (day, salt)
        assert practice["notebook_sha256"] == host["notebook"] and score["viewport"] == viewport
        with tarfile.open(folder / "game.tar.gz") as archive:
            turns = [json.loads(line) for line in archive.extractfile("turns.jsonl")]
        streams[role] = {t["frame"]: (t["tool"], t["params"]) for t in turns}
        hints = [m for m in moves if m["square"] is None and (m["response"] or {}).get("new_flags")]
        last_hint = hints[-1] if hints else None
        opened_targets = {c["frame"] for c in score["clicks"] if c["acknowledged"] and c.get("after") == "open"}
        next_safe = next((m for m in moves if last_hint and m["frame"] > last_hint["response"]["frame"]
                          and m["frame"] in opened_targets and (m["response"] or {}).get("newly_opened")), None)
        receipt = json.loads((folder / "gateway.json").read_bytes())
        rows[role] = dict(
            host=host["system"], arch=host["arch"], notebook=host["notebook"],
            seed=score["seed"], opening=score["opening"], archive_sha256=receipt["archive_sha256"],
            decisions=score["decisions"], drawn=score["drawn"], seconds=score["seconds"],
            missing=sorted(set(range(4, 1200, 4)) - set(frames)), headings=score["headings"],
            unknown_pictures=score["unknown_pictures"], action_errors=score["errors"],
            all_clicks_acknowledged=all(c["acknowledged"] for c in score["clicks"]),
            safe=score["final_open"], flags=score["final_flags"], hint_flags=len(hints),
            last_hint=last_hint, first_safe_after_last_hint=next_safe,
        )
    old, new = rows["release"], rows["trial"]
    assert (old["seed"], old["opening"]) == (new["seed"], new["opening"])
    left, right = streams["release"], streams["trial"]
    frames = sorted(left.keys() | right.keys())
    first = next((f for f in frames if left.get(f) != right.get(f)), None)
    return dict(case=case, players=rows,
                first_different_frame=first, first_difference=None if first is None else
                {"previous": left.get(first), "trial": right.get(first)},
                matched_inputs=sum(left.get(f) == right.get(f) for f in frames))

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("captures", type=Path)
    parser.add_argument("case")
    parser.add_argument("--study", type=Path, default=STUDY)
    opts = parser.parse_args()
    print(json.dumps(scan(opts.captures, opts.case, opts.study), indent=2))
