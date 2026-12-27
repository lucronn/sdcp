"""Reconcile the two Linux downloads and saved Mac players on the same four starter games."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parents[1] / "falling-blocks/first-shift"
sys.path.insert(0, str(PREVIOUS))
from check_linux import compare, read, verify_run
from check_entry import mac


def compare_starters(previous, current):
    result = compare(previous, current)
    trials = result["comparison"]
    assert len(trials) == 4
    for name, data in trials.items():
        old, before = previous[0][name]
        new, after = current[0][name]
        assert old.keys() == new.keys() and len(old) == 149
        assert before["clean"] and after["clean"]
        assert previous[1][name] == current[1][name] == 0
        assert before["seed"] == after["seed"] and before["unit"] == after["unit"]
        if name != "blarglike":
            continue
        first = None
        for frame in sorted(old):
            left, right = old[frame], new[frame]
            assert left["image_sha256"] == right["image_sha256"]
            a, b = (left["tool"], left["params"]), (right["tool"], right["params"])
            if a != b:
                first = dict(frame=frame, jpeg=left["image_sha256"], selected=list(a), trial=list(b))
                break
        data["first_change"] = first
        if first:
            assert before["evidence"] == after["evidence"] == "attempt_hud"
            assert not before["lower_bound"] and not after["lower_bound"]
            data["qualifies"] = after["value"] >= before["value"]
    result["passed"] = all(game["qualifies"] for game in trials.values())
    return result


def ubuntu(cache):
    runs = read(HERE / "ubuntu-records.json")
    previous = read(PREVIOUS / "selection.json")
    selected_package = read(PREVIOUS / "package.json")
    reference = verify_run(cache, read(PREVIOUS / "ubuntu-records.json")["trial"], selected_package, previous)
    control = verify_run(cache, runs["selected"], selected_package, previous)
    candidate = read(HERE / "candidate.json")
    url = f"https://github.com/lucronn/sdcp/releases/download/{candidate['release']}/sdcp-contest.ipynb"
    trial = verify_run(cache, runs["trial"], read(HERE / "package.json"),
                       dict(candidate, size=runs["notebook_bytes"], url=url))
    repeat = compare(reference[:2], control[:2])
    matchup = compare_starters(control[:2], trial[:2])
    return dict(selected_repeat=repeat, comparison=matchup, selected=control[2], trial=trial[2],
                passed=repeat["passed"] and matchup["passed"])


def verify(cache):
    linux = ubuntu(cache)
    assert linux == read(HERE / "ubuntu.json")
    selected = read(HERE / "selection.json")
    assert selected["previous"] == read(PREVIOUS / "selection.json")["release"]
    assert selected["kaggle_version"] == read(HERE / "hosted.json")["version"]
    before = mac(cache, PREVIOUS, PREVIOUS / "mac-entry-archive.json")
    saved = mac(cache, HERE, HERE / "mac-entry-archive.json")
    comparison = compare_starters(before, saved)
    return dict(mac=comparison, ubuntu_sha256=sha256((HERE / "ubuntu.json").read_bytes()).hexdigest(),
                passed=comparison["passed"] and linux["passed"])


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("--ubuntu", action="store_true")
    parser.add_argument("--check", action="store_true")
    if not __debug__:
        parser.error("Enable assertions for verification")
    args = parser.parse_args()
    report = ubuntu(args.cache) if args.ubuntu else verify(args.cache)
    if args.check:
        assert report == read(HERE / ("ubuntu.json" if args.ubuntu else "entry.json"))
        assert report["passed"]
        print("Verified all four starter games")
    else:
        print(json.dumps(report, indent=2, allow_nan=False))
