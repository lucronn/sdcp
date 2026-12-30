"""Compare reply sequences across fresh boards after scoring, using archived SDK requests."""
from argparse import ArgumentParser
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import sys
import tarfile


def read(path, digest):
    data = path.read_bytes()
    assert sha256(data).hexdigest() == digest, path
    return json.loads(data)


def sequence(root, summary, name, role):
    arm = summary["games"][name]["live"][role]
    folder = root / "episodes" / name
    report = read(folder / f"{role}.json", arm["report"])
    assert report["registration"] == summary["registration"] and report["notebook"] == summary["players"][role]
    archive = folder / f"{role}.tar.xz"
    assert sha256(archive.read_bytes()).hexdigest() == report["archive"]["sha256"]
    with tarfile.open(archive, "r:xz") as camera:
        data = camera.extractfile(f"{role}/turns.jsonl").read()
    card = report["recorded"]
    assert sha256(data).hexdigest() == card["evidence"]["turns.jsonl"]
    rows = [json.loads(line) for line in data.splitlines()]
    assert [r["frame"] for r in rows] == list(range(4, 1200, 4))
    actions = [[r["tool"], r["params"]] for r in rows]
    assert all(r["previous"]["ok"] for r in rows[1:])
    score = card["scores"]["60"]
    assert score["points"] == arm["points"]["60"]
    details = dict(points=score["points"], peak_frame=score["frame"], unread=score["unread"],
                   presses=card["calls"]["press_key"],
                   replies=sha256(json.dumps(actions, sort_keys=True).encode()).hexdigest())
    return details, [r["image_sha256"] for r in rows]


def measure(root):
    outcome = json.loads((root / "outcome.json").read_bytes())
    lock = read(root / "freeze.json", outcome["freeze"])
    boards, comparisons = {}, []
    for name in lock["games"]:
        for role in lock["players"]:
            group = f"{name}/{role}"
            results, pictures = {}, {}
            for cohort in lock["cohorts"]:
                if cohort == "recovery":
                    continue
                folder = root / cohort
                summary = read(folder / "summary.json", outcome["summaries"][cohort])
                assert summary["players"] == lock["players"]
                results[cohort], pictures[cohort] = sequence(folder, summary, name, role)
            boards[group] = results
            for a, b in combinations(results, 2):
                if results[a]["replies"] != results[b]["replies"]:
                    continue
                unequal = [i * 4 for i, (x, y) in enumerate(zip(pictures[a], pictures[b], strict=True), 1) if x != y]
                comparisons.append(dict(group=group, cohorts=[a, b], same_actions=299,
                                        different_jpegs=len(unequal), first_different_frame=next(iter(unequal), None),
                                        scores=[results[a]["points"], results[b]["points"]]))
    return dict(boards=boards, identical_replies=comparisons)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("evidence", type=Path)
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    print(json.dumps(measure(cli.parse_args().evidence), indent=2, allow_nan=False))
