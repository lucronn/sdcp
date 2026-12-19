"""Qualify the reporting change against labeled pixels and unchanged contestant notebooks."""

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
from tempfile import TemporaryDirectory

from games import BENCH, COLUMNS, HERE, SPEND, bank, base, brief, pictures, sample_turns
from optical import archived, hud, load


def reader_pair():
    ids = load(HERE / "identity.json")
    previous = BENCH / "cave-three-nine/selection"
    with TemporaryDirectory() as temp:
        path = Path(temp) / "cave_practice_digits.py"
        path.write_bytes((BENCH / "cave-practice-readback" / path.name).read_bytes())
        assert (
            sha256(path.read_bytes()).hexdigest()
            == load(previous / "identity.json")["parent_observer"]
        )

        def apply(diff, expected):
            subprocess.run(["git", "apply", "-"], cwd=temp, input=diff, check=True)
            assert sha256(path.read_bytes()).hexdigest() == expected
            return run_path(str(path))["cave_number"]

        old = apply((previous / "practice.patch").read_bytes(), ids["practice_reader"])
        patch = (HERE / "practice.patch").read_bytes()
        assert sha256(patch).hexdigest() == ids["observer_patch"]
        new = apply(patch, ids["trial_observer"])
    return old, new


def evaluate(fields, old, new):
    counts = Counter()
    differences = []
    for key, mask, printed in fields:
        if printed is None:
            counts["ungraded"] += 1
            continue
        a, b = old(mask, 0), new(mask, 0)
        counts["graded"] += 1
        counts["previous_correct"] += a == printed
        counts["revised_correct"] += b == printed
        counts["previously_correct_became_wrong"] += a == printed and b != printed
        if a != b:
            differences.append(dict(key=key, printed=printed, previous=a, revised=b))
    return dict(counts=dict(counts), changes=differences)


def archive_fields():
    known = {}
    for mask, printed, _ in archived():
        key = sha256(mask.tobytes()).hexdigest()
        if key in known:
            assert known[key] == printed
            continue
        known[key] = printed
        yield key, mask, printed


def scheduled_fields(labels):
    for name, marked in labels.items():
        record = base["read"](HERE / "games" / (name + ".json.gz"))
        originals = bank(name)
        for t, entry in zip(sample_turns(record), marked, strict=True):
            assert t["frame"] == entry["frame"] and len(entry["printed"]) == 3
            ink = hud(originals[t["image_sha256"]])
            for x, printed in zip(COLUMNS, entry["printed"], strict=True):
                yield (
                    [name, t["frame"], x],
                    ink.crop((x, 0, x + 80, ink.height)),
                    printed,
                )


def live(name, folder, previous_name, read):
    ids = load(HERE / "identity.json")
    installed = base["read"](folder / (previous_name + ".json.gz"))
    current = base["read"](HERE / "games" / (name + ".json.gz"))
    before = base["summarize"](
        previous_name, games=folder, identity=HERE / "identity.json", role="parent"
    )
    with TemporaryDirectory() as temp:
        study = Path(temp) / "identity.json"
        study.write_text(json.dumps(dict(ids, practice_reader=ids["trial_observer"])))
        after = base["summarize"](
            name, games=HERE / "games", identity=study, role="parent"
        )
    assert (installed["source"], installed["ready"]) == (
        current["source"],
        current["ready"],
    )
    assert (
        before["date"] == after["date"]
        and installed["practice"]["minutes"] == current["practice"]["minutes"]
    )
    originals = bank(name)
    turns = {r["frame"]: r for r in current["turns"]}
    policy = {s["frame"]: s for s in current["policy"]}

    def inspect(t):
        scene, board, ink = pictures["read_scene"](originals[t["image_sha256"]])
        assert scene == "battle"
        return board, [read(ink, x) for x in COLUMNS]

    payments = [
        pictures["payment"](v, turns, policy, inspect)
        for v in current["practice"]["cave_builds"]["verified"]
    ]
    return dict(
        installed=brief(installed, before),
        revised=brief(current, after),
        comparison=base["comparison"](installed, current),
        payments=payments,
    )


def verify():
    old, new = reader_pair()
    return dict(
        archived=evaluate(archive_fields(), old, new),
        scheduled=evaluate(scheduled_fields(load(HERE / "labels.json")), old, new),
        mac=live("mac-recorder", SPEND / "games", "mac-parent", new),
        linux=live("linux-recorder", HERE / "games", "linux-control", new),
    )


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
