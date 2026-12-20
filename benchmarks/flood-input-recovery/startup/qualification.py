"""Release only when the registered game, timing, notebook and repeat checks agree."""

from hashlib import sha256
import json
import runpy
import sys

from verify import CONTROL, HERE, first, inspect, read


def qualify():
    report = first()
    assert report == read(HERE / "first.json")
    evidence = read(CONTROL / "boards.json")["games"]
    replays = {
        k: dict(turns=v["observations"], digest=v["action_digest"])
        for k, v in evidence.items()
    }
    for host in ("mac", "linux"):
        assert read(HERE / (host + "-replays.json")) == replays
    sys.path.insert(0, str(CONTROL))
    stock = runpy.run_path(str(CONTROL / "audit.py"))["stock"](
        HERE / "candidate.ipynb", study=HERE
    )
    criteria = dict(report["criteria"])
    criteria["stock_sdk"] = stock["clean_participant"] and stock["replies"] == 29
    repeats = {}
    if (HERE / "mac-exact-public-exit.json").exists():
        exact = read(HERE / "mac-exact-libraries.json")
        assert exact["control"] == read(HERE / "mac-libraries.json")["control"]
        assert exact["trial"] == exact["control"]
        repeats["mac_exact_files"] = inspect("mac", "mac-exact-public")
    if report["repeat_required"]:
        binaries = read(HERE / "linux-repeat-libraries.json")
        assert (
            binaries["control"]
            == read(HERE / "linux-libraries.json")["control"]
            == binaries["trial"]
        )
        repeats["linux_fresh_process"] = inspect("linux", "linux-repeat-public")
        for name in ("linux_fresh_process", "mac_exact_files"):
            criteria[name] = name in repeats and all(repeats[name]["criteria"].values())
    old = read(CONTROL / "selection.json")
    assert not old["installed"] and old["expected_notebook"] == report["parent"]
    return dict(
        parent=report["parent"],
        control=report["control"],
        candidate=report["candidate"],
        criteria=criteria,
        hosts={
            k: {n: v[n] for n in ("tests", "all_game_turns", "outcomes")}
            for k, v in report["hosts"].items()
        },
        stock=stock,
        repeats=repeats,
        flood_replayed=sum(x["turns"] for x in replays.values()),
        first_sha256=sha256((HERE / "first.json").read_bytes()).hexdigest(),
        selection_supported=all(criteria.values()),
    )


if __name__ == "__main__":
    print(json.dumps(qualify(), indent=2))
