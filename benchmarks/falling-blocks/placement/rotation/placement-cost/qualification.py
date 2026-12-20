"""Apply the existing four-game selection rules to the frozen placement optimization."""

import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROTATION = HERE.parent
BENCH = ROTATION.parents[2]
sys.path[:0] = [
    str(BENCH / "growing-trail/long-games"),
    str(BENCH / "decision-timing/notebook-cpu"),
    str(BENCH / "decision-timing/decision-grid"),
]
from check_selection import check as check_active
from circuits import circuit, compare
from check_external import contents
from ordinary_outcomes import ordinary_measures
from practice_timing import following_gap, reply_intervals


def read(path):
    return json.loads(path.read_bytes())


def identities():
    ids = read(HERE / "identity.json")
    builds = [read(HERE / (host + "-build.json")) for host in ("mac", "linux")]
    assert builds[0] == builds[1] and builds[0]["changed"] == ["falling-blocks"]
    assert all(builds[0][key] == value for key, value in ids.items())
    prior = read(ROTATION / "release-identity.json")
    assert (
        prior["candidate"] == ids["previous"]
        and prior["module"] == ids["previous_module"]
    )
    assert (
        prior["agent"] == ids["agent"]
        and prior["builder_after"] == builds[0]["builder"]
    )
    return dict(
        candidate=ids["candidate"],
        parent=ids["previous"],
        module=ids["candidate_module"],
        parent_module=ids["previous_module"],
        agent=ids["agent"],
        parent_agent=ids["agent"],
        builder_before=builds[0]["builder"],
        builder_after=builds[0]["builder"],
    )


def race_opening(archive, turns):
    files = contents(archive)
    first, second = list(turns.values())[:2]
    event = json.loads(files["notebook/agent-timings.jsonl"].splitlines()[0])
    recorded = json.loads(files["games/off_line/decision-timings.jsonl"].splitlines()[0])
    assert event["frame"] == recorded["frame"] == first["frame"]
    intervals = reply_intervals(first, event, event["agent_clock"]["session"])
    gap = following_gap(first, second)
    assert intervals == recorded["intervals"] and gap == recorded.get("following_gap")
    assert event["agent_thread_cpu_ns"] == recorded["agent_thread_cpu_ns"]
    return dict(
        frame=first["frame"],
        next_frame=second["frame"],
        gateway_ms=first["relay_ms"],
        agent_elapsed_ms=round(intervals["agent_ns"] / 1e6, 3),
        agent_thread_cpu_ms=round(event["agent_thread_cpu_ns"] / 1e6, 3),
        following_gap=gap,
    )


def ordinary():
    ids = identities()
    hosts = {}
    for host in ("mac", "linux"):
        before, old = circuit(ROTATION / (host + "-trial.tar.xz"), ids["parent"])
        trial_archive = HERE / (host + "-trial.tar.xz")
        after, new = circuit(trial_archive, ids["candidate"])
        assert before["served"]["falling_blocks"] == ids["parent_module"]
        assert after["served"]["falling_blocks"] == ids["module"]
        for key in ("agent", "paddle", "growing_trail"):
            assert before["served"][key] == after["served"][key]
        assert before["served"]["agent"] == ids["agent"]
        assert (
            list(before["games"])
            == list(after["games"])
            == ["off_line", "blarglike", "cavebots", "asteroid_capitalist"]
        )
        assert all(
            game["seed"] == before["games"][n]["seed"]
            for n, game in after["games"].items()
        )
        hosts[host] = dict(
            control=before, trial=after, comparison=compare(old, new),
            candidate_race_opening=race_opening(trial_archive, new["off_line"]),
        )
    return hosts


def decision():
    ids = identities()
    timing = read(HERE / "timings.json")
    moves = read(HERE / "actions.json")
    assert set(timing) == set(moves) == {"repeat", "fresh"}
    games = read(HERE / "live.json")
    criteria = dict(games["criteria"])
    for name in timing:
        criteria[name + "_timing"] = timing[name]["passed"]
        criteria[name + "_controls"] = moves[name]["matching_controls"] == 2999
    native, hosts = ordinary_measures(HERE, ids, ordinary())
    criteria.update(native)
    return dict(
        candidate=ids["candidate"],
        parent=ids["parent"],
        criteria=criteria,
        selection_supported=all(criteria.values()),
        hosts=hosts,
    )


def installed():
    return check_active(
        HERE,
        ROTATION,
        module_name="falling_blocks",
        identity_file="release-identity.json",
    )


if __name__ == "__main__":
    reports = dict(
        identities=identities, ordinary=ordinary, decision=decision, installed=installed
    )
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", choices=reports)
    print(json.dumps(reports[parser.parse_args().report](), indent=2))
