"""Rebuild the owned-mask notebook and reconstruct both hosts' qualification."""

import argparse
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import re
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from verify import (
    ROLES,
    check_game,
    extract,
    native_digest,
    paired_diagnostic,
    read,
    unpack,
)

sys.path.insert(0, str(HERE.parents[2] / "unfamiliar-paddle"))
from check_circuits import circuit, compare


def stock_circuit(host, ids):
    runs, moves = [], []
    for role in ROLES:
        record, actions = circuit(
            HERE / (host + "-circuit-" + role + ".tar.xz"), ids[role]
        )
        runs.append(record["games"])
        moves.append(actions)
    comparisons = compare(*moves)
    games = {}
    for game in runs[0]:
        a, b = [x[game] for x in runs]
        assert a["seed"] == b["seed"]
        keys = {
            "off_line": ("points", "last_points"),
            "blarglike": ("points", "last_points"),
            "cavebots": ("paid_buildings", "longest_observed_battle_s"),
            "asteroid_capitalist": ("dollars", "last_dollars"),
        }[game]
        assert (a["organizer_score"] is None) == (b["organizer_score"] is None)
        passed = (
            all(b["outcome"][k] >= a["outcome"][k] for k in keys)
            and b["turns"] >= a["turns"]
            and not any(b[k] for k in ("refused", "errors", "dropped"))
            and (
                a["organizer_score"] is None
                or b["organizer_score"] >= a["organizer_score"]
            )
        )
        games[game] = dict(
            installed=a, candidate=b, frame_comparison=comparisons[game], passed=passed
        )
    return games


def qualify(root, sdk=None):
    ids = read(HERE / "builds.json")
    original = HERE.parents[1] / "visible-cap/installed.ipynb"
    candidate = HERE / "candidate.ipynb"
    libraries = [native_digest(p) for p in (original, candidate)]
    assert [k for k in libraries[0] if libraries[0][k] != libraries[1][k]] == [
        "change_grid_v1.so"
    ]
    assert [v["change_grid_v1.so"] for v in libraries] == [
        ids["sdcp_change_grid.c"][r] for r in ROLES
    ]
    versions = {r: unpack(r, root / r, directory=HERE) for r in ROLES}
    for source in versions["installed"].glob("*.py"):
        if source.name not in {"agent.py", "change_scan.py"}:
            assert (
                source.read_bytes()
                == (versions["candidate"] / source.name).read_bytes()
            )
    for role in ROLES:
        assert (
            sha256((versions[role] / "change_scan.py").read_bytes()).hexdigest()
            == ids["change_scan.py"][role]
        )
    subprocess.run(
        [sys.executable, HERE.parent / "test_planes.py", versions["candidate"]],
        check=True,
        stdout=sys.stderr,
    )
    sys.path.insert(0, str(versions["candidate"]))
    import agent

    from change_scan import rgb_planes

    rgb = bytes((0, 64, 255)) * (37 * 5)
    held = rgb_planes(rgb, 37, 5, agent.race_color_tables(), agent._RACE_BITS)
    assert all(type(plane) is bytes and len(plane) == 185 for plane in held)
    assert len({id(plane) for plane in held}) == 7
    changed = rgb_planes(
        bytes(len(rgb)), 37, 5, agent.race_color_tables(), agent._RACE_BITS
    )
    assert held[0] == bytes([255]) * 185 and changed[0] == bytes(185)

    fresh, archive = root / "fresh", root / "heldout"
    extract(HERE / "races.tar.xz", fresh)
    extract(HERE.parents[1] / "next-refill/races.tar.xz", archive)

    @lru_cache(32)
    def picture(key):
        data = (fresh / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(data).hexdigest() == key
        return data

    hosts, criteria = {}, {}
    for host in ("mac", "linux"):
        game = archive / (host + "-installed")
        lines = (game / "packets.jsonl").read_bytes().splitlines()
        frames = [json.loads(line)["frame"] for line in lines]
        assert len(frames) > 400
        paired = paired_diagnostic(
            HERE / (host + "-paired.json"), frames, pinned=(host == "linux")
        )
        speed = 100 * (
            1 - paired["median_full_pass_ms"][1] / paired["median_full_pass_ms"][0]
        )
        criteria[host + "_cpu"] = speed >= 8
        archived_masks, games, actions, openings = [], [], [], []
        for role in ROLES:
            audited = read(HERE / (host + "-" + role + "-masks.json"))
            assert [s[0] for s in audited["samples"]] == frames and audited[
                "boards"
            ] == len(frames)
            archived_masks.append(audited["masks"])
            folder = fresh / (host + "-" + role)
            served = read(HERE / "served.json")[folder.name]
            assert served == {"notebook": ids[role]} | {
                f: ids[f][role]
                for f in ("change_scan.py", "agent.py", "mask_windows.py")
            }
            delivered = [
                json.loads(l)["frame"]
                for l in (folder / "packets.jsonl").read_bytes().splitlines()
            ]
            missing = sorted(set(range(4, 900, 4)) - set(delivered))
            summary, turns, packets, opening = check_game(
                folder,
                agent,
                picture,
                ids[role],
                45,
                day="2026-12-30",
                expected_salt="sdcp-owned-planes-" + host,
                expected_missing=missing,
            )
            for turn, packet in zip(turns, packets[1:]):
                ack = packet["last_action"]
                assert (
                    ack["ok"]
                    and ack["tool"] == turn["tool"]
                    and ack["run_frame"] <= packet["frame"]
                )
            games.append(
                summary
                | dict(
                    relay_median_ms=median(t["relay_ms"] for t in turns),
                    missing_frames=missing,
                )
            )
            actions.append(turns)
            openings.append(opening)
            if sdk:
                for footage in (game, folder):
                    output = subprocess.check_output(
                        [
                            sys.executable,
                            HERE.parent / "measure.py",
                            "worker",
                            footage,
                            versions[role],
                            sdk,
                            role,
                            "--inspect",
                        ]
                    )
                    if footage == game:
                        assert json.loads(output)["masks"] == archived_masks[-1]
        assert archived_masks[0] == archived_masks[1] and len(archived_masks[0]) == 64
        assert (
            games[0]["seed"] == games[1]["seed"]
            and openings[0]["layout_sha256"] == openings[1]["layout_sha256"]
        )
        a, b = games
        criteria[host + "_race"] = (
            b["displayed_peak"] >= a["displayed_peak"]
            and b["decisions"] >= a["decisions"]
            and b["finishes"] <= a["finishes"]
            and not any(b[k] for k in ("errors", "dropped", "refused"))
        )
        suite = (HERE / (host + "-suite.txt")).read_text()
        tested = re.search(r"Ran (\d+) tests in ", suite)
        assert tested and int(tested[1]) >= 382 and suite.rstrip().endswith("\nOK")
        circuit_games = stock_circuit(host, ids)
        criteria[host + "_four_games"] = all(
            r["passed"] for r in circuit_games.values()
        )
        samples = list(zip(*actions))
        hosts[host] = dict(
            paired=paired,
            cpu_reduction_percent=speed,
            matching_archived_masks=7 * len(frames),
            tests=int(tested[1]),
            races=games,
            circuits=circuit_games,
            fresh_same_pictures=sum(
                x["image_sha256"] == y["image_sha256"] for x, y in samples
            ),
            fresh_same_actions=sum(
                (x["tool"], x["params"]) == (y["tool"], y["params"]) for x, y in samples
            ),
            all_game_turns=[
                sum(r[role]["turns"] for r in circuit_games.values()) for role in ROLES
            ],
        )
    return dict(
        parent=ids["installed"],
        candidate=ids["candidate"],
        hosts=hosts,
        criteria=criteria,
        selection_supported=all(criteria.values()),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sdk", type=lambda s: Path(s).resolve())
    args = parser.parse_args()
    with TemporaryDirectory() as temporary:
        print(json.dumps(qualify(Path(temporary), args.sdk), indent=2))
