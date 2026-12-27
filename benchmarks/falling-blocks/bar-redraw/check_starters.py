"""Verify the bar-redraw starters against the selected cleared-entry notebook on each host."""
from argparse import ArgumentParser
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
SELECTED = HERE.parent / "cleared-entry"
PUBLIC = "https://github.com/lucronn/sdcp"


def load_starters():
    # Both studies import a module named build_player. The older checker needs
    # its own SELECTED constant even when the bar-redraw builder loaded first.
    paths = sys.path.copy()
    builder = sys.modules.pop("build_player", None)
    try:
        sys.path.insert(0, str(SELECTED))
        spec = spec_from_file_location("cleared_starters", SELECTED / "check_starters.py")
        module = module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path[:] = paths
        if builder is None:
            sys.modules.pop("build_player", None)
        else:
            sys.modules["build_player"] = builder


starters = load_starters()
read = starters.read


def candidate_pin(records):
    candidate = read(HERE / "candidate.json")
    package = read(HERE / "package.json")
    assert candidate["release"] == HERE.name
    assert all(candidate[k] == package[k] for k in ("notebook", "source"))
    size = records["notebook_bytes"]
    assert type(size) is int and size > 0
    return dict(candidate, size=size, url=f"{PUBLIC}/releases/download/{HERE.name}/sdcp-contest.ipynb")


def receipt(record, role):
    name = f"ubuntu-bar-{role}.zip"
    assert record["name"] == name
    assert all(type(record[k]) is int and record[k] > 0 for k in ("run", "attempt", "artifact", "bytes"))
    if role == "published":
        assert record["url"] == f"{PUBLIC}/actions/runs/{record['run']}/artifacts/{record['artifact']}"
    else:
        assert record["url"] == f"{PUBLIC}/releases/download/{HERE.name}/{name}"
    return record


def ubuntu(cache):
    runs = read(HERE / "ubuntu-records.json")
    selected = receipt(runs["selected"], "selected")
    trial = receipt(runs["trial"], "trial")
    assert selected["commit"] == trial["commit"]
    earlier = read(SELECTED / "ubuntu-records.json")["trial"]
    assert earlier["name"] == "ubuntu-cleared-trial.zip"
    for key in ("run", "artifact"):
        assert len({earlier[key], selected[key], trial[key]}) == 3
    pin = read(SELECTED / "selection.json")
    original = starters.linux_run(cache, earlier, SELECTED, pin)
    control = starters.linux_run(cache, selected, SELECTED, pin, selected=True)
    candidate = starters.linux_run(cache, trial, HERE, candidate_pin(runs))
    repeat = starters.compare(original[:2], control[:2])
    matchup = starters.compare(control[:2], candidate[:2])
    return dict(selected_repeat=repeat, comparison=matchup, selected=control[2], trial=candidate[2],
                passed=repeat["passed"] and matchup["passed"])


def check_selection():
    selection = read(HERE / "selection.json")
    expected = candidate_pin(read(HERE / "ubuntu-records.json"))
    assert all(selection[key] == value for key, value in expected.items())
    assert selection["previous"] == read(SELECTED / "selection.json")["release"]
    assert selection["kaggle_version"] == read(HERE / "hosted.json")["version"]
    return selection


def mac(cache, study, filename):
    archive = read(study / "mac-entry-archive.json")
    assert archive["name"] == filename
    assert archive["url"] == f"{PUBLIC}/releases/download/{study.name}/{filename}"
    host = read(study / "hosted.json")
    assert host["is_private"] is True and host["competition_sources"] == ["generalist-gaming-agent"]
    assert all(host[k] is False for k in ("enable_internet", "enable_gpu", "enable_tpu"))
    return starters.mac_run(cache, study)


def verify(cache):
    linux = ubuntu(cache)
    assert linux == read(HERE / "ubuntu.json")
    if (HERE / "selection.json").is_file():
        check_selection()
    previous = mac(cache, SELECTED, "mac-cleared-returned.zip")
    saved = mac(cache, HERE, "mac-bar-returned.zip")
    matchup = starters.compare(previous[:2], saved[:2])
    return dict(mac=matchup, ubuntu_sha256=starters.digest(HERE / "ubuntu.json"),
                passed=linux["passed"] and matchup["passed"])


def published(cache):
    selection = check_selection()
    runs = read(HERE / "ubuntu-records.json")
    fresh = receipt(read(cache / "published.json"), "published")
    for key in ("run", "artifact"):
        assert fresh[key] not in {runs["selected"][key], runs["trial"][key]}
    trial = starters.linux_run(cache, receipt(runs["trial"], "trial"), HERE, selection)
    current = starters.linux_run(cache, fresh, HERE, selection, selected=True)
    match = starters.compare(trial[:2], current[:2])
    return dict(match=match, summary=current[2], passed=match["passed"])


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("cache", type=Path, help="Directory containing downloaded runs")
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument("--ubuntu", action="store_true")
    mode.add_argument("--published", action="store_true", help="Check the selected run in CACHE/published.json")
    cli.add_argument("--check", action="store_true")
    if not __debug__:
        cli.error("Enable assertions for verification")
    args = cli.parse_args()
    if args.published:
        report = published(args.cache)
    elif args.ubuntu:
        report = ubuntu(args.cache)
    else:
        report = verify(args.cache)
    if args.check:
        if not args.published:
            assert report == read(HERE / ("ubuntu.json" if args.ubuntu else "entry.json"))
        assert report["passed"]
        print("Matched four results, 596 pictures and commands, and 592 clean following receipts per player")
    else:
        print(json.dumps(report, indent=2, allow_nan=False))
