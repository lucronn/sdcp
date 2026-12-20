"""Read the four organizer races, repeat the motion check, and replay the generated courses."""

import argparse
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

from contact_check import archived, mask_examples
from play_courses import HERE, SEED_START, SEED_STEP
from runtime import unpack
from verify import course_results
from check import check_game

ROLES = ("installed", "candidate")
HOSTS = ("mac", "linux")


def read(path):
    return json.loads(path.read_bytes())


def extract(archive, directory):
    directory.mkdir()
    with tarfile.open(archive) as reader:
        reader.extractall(directory, filter="data")


def compare_games(installed, trial):
    baseline, actions, _, opening = installed
    candidate, controls, _, second = trial
    assert (
        baseline["seed"] == candidate["seed"]
        and opening["layout_sha256"] == second["layout_sha256"]
    )
    assert all(opening[k]["image_sha256"] == second[k]["image_sha256"] for k in ("menu", "start"))
    by_frame = {r["frame"]: r for r in controls}
    simultaneous = [(r, by_frame[r["frame"]]) for r in actions if r["frame"] in by_frame]
    chronological = list(zip(actions, controls))

    def command(row):
        return row["tool"], row["params"]

    return dict(
        seed=baseline["seed"],
        opening_layout=opening["layout_sha256"],
        difference=candidate["displayed_peak"] - baseline["displayed_peak"],
        extra_finishes=candidate["finishes"] - baseline["finishes"],
        start_frames=[opening["start"]["frame"], second["start"]["frame"]],
        common_grid_times=len(simultaneous),
        identical_at_common_times=sum(
            a["image_sha256"] == b["image_sha256"] for a, b in simultaneous
        ),
        paired_decisions_in_order=len(chronological),
        same_pictures_in_order=sum(
            a["image_sha256"] == b["image_sha256"] for a, b in chronological
        ),
        same_requests_in_order=sum(command(a) == command(b) for a, b in chronological),
        scores_at_last_paired_picture=[r["race_score"] for r in chronological[-1]],
        first_reply_applied_at=[
            actions[1]["previous"]["run_frame"],
            controls[1]["previous"]["run_frame"],
        ],
    )


def verify(work, exact=False, sdk=None, figure=False):
    builds = read(HERE / "builds.json")
    served = read(HERE / "served.json")
    versions = {role: unpack(role, work / role, directory=HERE) for role in ROLES}
    for source in versions["installed"].glob("*.py"):
        if source.name != "agent.py":
            assert source.read_bytes() == (versions["candidate"] / source.name).read_bytes()
    assert (versions["installed"] / "mask_windows.c").read_bytes() == (
        versions["candidate"] / "mask_windows.c"
    ).read_bytes()
    sys.path.insert(0, str(versions["candidate"]))
    import agent

    mask_examples(agent)
    old = work / "older"
    fresh = work / "fresh"
    extract(HERE.parent / "next-refill/races.tar.xz", old)
    extract(HERE / "races.tar.xz", fresh)
    geometry = archived(agent, old, export=work / "illustration" if figure else None)
    if figure:
        from draw_collision import draw

        draw(work / "illustration")
    assert geometry == read(HERE / "geometry.json")

    @lru_cache(32)
    def picture(key):
        blob = (fresh / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(blob).hexdigest() == key
        return blob

    def replay(folder, role):
        args = [sys.executable, HERE / "contact_replay.py", folder, versions[role], sdk]
        return json.loads(subprocess.check_output(args))

    games = {}
    courses = {}
    control_counts = read(HERE / "control-replays.json")
    for role in ROLES:
        courses[role] = course_results(
            role, exact, directory=HERE, seed_start=SEED_START, seed_step=SEED_STEP
        )
        if sdk:
            assert replay(old / "mac-installed", role) == read(
                HERE / ("archived-" + ("trial" if role == "candidate" else role) + ".json")
            )
        for host in HOSTS:
            name = host + "-" + role
            folder = fresh / name
            result = check_game(
                folder,
                agent,
                picture,
                builds[role],
                90,
                day="2026-12-28",
                expected_salt="sdcp-orange-road-" + host,
                expected_missing=(8,) if name == "linux-installed" else (),
            )
            summary, turns, packets, _ = result
            row = read(folder / "gga_run_details.json")["per_game_results"][0]
            practice = read(folder / "practice.json")
            summary["replaced"] = row["cadence_stats"]["replaced"]
            assert served[name]["agent.py"] == practice["source_sha256"] == builds["agent.py"][role]
            assert served[name]["mask_windows.py"] == builds["mask_windows.py"][role]
            for command, reply in zip(turns, packets[1:]):
                ack = reply["last_action"]
                assert (
                    command["tool"] == ack["tool"]
                    and ack["ok"]
                    and ack["run_frame"] <= reply["frame"]
                )
            assert control_counts[name] == {"matched": summary["decisions"], "changed": 0}
            if sdk:
                controls = replay(folder, role)
                assert controls["matched"] == summary["decisions"] and not controls["changed"]
            if name == "linux-installed":
                assert practice["decision_grid"]["gap_receipts"] == [
                    {
                        "issued_frame": 4,
                        "next_frame": 12,
                        "already_rendered": 1,
                        "wall_clock_only": 0,
                        "unresolved": 0,
                        "run_frame": 11,
                        "received_frame": 11,
                        "wall_latency_s": packets[1]["last_action"]["wall_latency_s"],
                    }
                ]
            if sdk and host == "linux":
                other = "installed" if role == "candidate" else "candidate"
                alternate = replay(folder, other)
                assert not alternate["changed"] and alternate["matched"] == summary["decisions"]
            games[name] = result
    if sdk:
        test = [
            sys.executable,
            HERE / "upstream_control.py",
            old / "mac-installed",
            versions["installed"],
            sdk,
        ]
        assert json.loads(subprocess.check_output(test)) == read(HERE / "upstream-control.json")
    pairs = {
        host: compare_games(games[host + "-installed"], games[host + "-candidate"])
        for host in HOSTS
    }
    clean = all(run[0]["decisions"] == 449 and run[0]["replaced"] == 0 for run in games.values())
    stock_ok = (
        clean
        and sum(v["difference"] for v in pairs.values()) >= 3
        and all(v["difference"] >= 0 and v["extra_finishes"] <= 0 for v in pairs.values())
    )
    other_ok = (
        courses["candidate"]["score"] >= courses["installed"]["score"]
        and courses["candidate"]["completed"] >= courses["installed"]["completed"]
    )
    return dict(
        geometry=geometry,
        games={name: v[0] for name, v in games.items()},
        pairs=pairs,
        courses=courses,
        organizer_gate=stock_ok,
        independent_gate=other_ok,
        qualified_for_long_race=stock_ok and other_ok,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--sdk", type=Path, help="Also repeat all control requests with the organizer SDK."
    )
    parser.add_argument("--exact-fixture-jpegs", action="store_true")
    parser.add_argument(
        "--figure", action="store_true", help="Rebuild the published collision illustration."
    )
    args = parser.parse_args()
    with TemporaryDirectory() as tmp:
        result = verify(
            Path(tmp),
            args.exact_fixture_jpegs,
            args.sdk.resolve() if args.sdk else None,
            args.figure,
        )
    print(json.dumps(result, indent=2))
