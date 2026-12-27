"""Verify the eight first games, cumulative clears and timing of the first new tap."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from statistics import median

from make import HERE, PREVIOUS, RELEASE
from visibility import compare_entry, full_view, recording
from score import score

ROLES = ("selected", "reveal", "descent", "combined")


def read(path):
    return json.loads(path.read_bytes())


def exposure_times(path, decisions, active):
    """On each camera, time the first full piece for every eligible partial strip."""
    camera = recording(path)
    observations = []
    for event in decisions["entries"]:
        frame = event["frame"]
        row = camera.turns[frame // 4 - 1]
        assert camera.timeline[frame] == event["image"]
        assert (row["tool"], row["params"]) == (
            ("press_key", {"key": "ArrowDown"}) if active else ("skip", {})
        )
        entry = camera.board_at(frame)
        strip = {(y, x) for x, y in event["strip"]}
        pile = entry.keys() - strip
        assert strip == {p for p in entry if p[0] == 0} and min(y for y, x in pile) >= 8
        assert pile == camera.board_at(frame - 4).keys()
        try:
            tick, _ = full_view(camera, frame, entry, strip, pile)
            observations.append(dict(frame=frame, full=tick, seconds=(tick - frame) / 20))
        except ValueError as exc:
            observations.append(dict(frame=frame, reason=str(exc)))
    times = [item["seconds"] for item in observations if "full" in item]
    return dict(issued=active, opportunities=len(observations), measured=len(times),
                median_s=median(times) if times else None, by_250_ms=sum(t <= .25 for t in times),
                observations=observations)


def compare():
    protocol = read(HERE / "protocol.json")
    goals = protocol["goals"]
    pins = dict(selected=read(RELEASE / "package.json"), descent=read(PREVIOUS / "package.json"),
                **read(HERE / "packages.json"))
    assert pins["reveal"]["parent"] == pins["descent"]["parent"] == pins["selected"]["source"]
    assert pins["combined"]["parent"] == pins["descent"]["source"]
    artifacts = read(HERE / "run.json")["artifacts"]
    controls = read(HERE / "controls.json")
    games, first = {}, {}
    for case, settings in protocol["boards"].items():
        by_role = {}
        archives = {r: HERE / f"{case}-{r}.tar.xz" for r in ROLES}
        for role, path in archives.items():
            group = "plain" if role in settings["plain"] else "paired"
            artifact = artifacts[f"board-{case}-{group}"]
            assert sha256(path.read_bytes()).hexdigest() == artifact["files"][path.name]
            result = score(path, pins[role]["notebook"], settings["salt"])
            assert result["falling_blocks"] == protocol["modules"][role]
            assert result["source"] == pins[role]["agent"]
            decisions = controls[f"{case}-{role}"]
            assert decisions["archive_sha256"] == result["archive_sha256"]
            assert decisions["replies"] == result["replies"]
            result["visibility"] = exposure_times(path, decisions, role in ("combined", "reveal"))
            by_role[role] = result
        games[case] = by_role
        first[case] = {
            "plain": compare_entry(archives["selected"], archives["reveal"]),
            "paired": compare_entry(archives["descent"], archives["combined"]),
        }

    totals = {r: sum(group[r]["rows"] for group in games.values()) for r in ROLES}
    primary = goals["primary"]
    checks = dict(
        distinct_seeds=len({g["selected"]["seed"] for g in games.values()}) == 2,
        starts=all(all(r["opening"] == group["selected"]["opening"] for r in group.values())
                   for group in games.values()),
        all_games=all(not game["failures"] and game["replies"] == goals["required_replies_per_game"]
                      and game["receipts"] == goals["required_receipts_per_game"]
                      for group in games.values() for game in group.values()),
        first_taps=all(f["matched"] for pair in first.values() for f in pair.values()),
        earlier=any((pair["paired"]["saved_s"] or 0) > 0 for pair in first.values()),
        survival=all((group[primary]["terminal"] or 3601) >= (group[r]["terminal"] or 3601)
                     for group in games.values() for r in ("selected", "descent")),
        boards=all(group[primary]["rows"] - group["selected"]["rows"]
                   >= goals["minimum_per_board_change_vs_selected"] for group in games.values()),
        gain=totals[primary] - totals["selected"] >= goals["total_gain_over_selected"],
        incremental=totals[primary] - totals["descent"] >= goals["total_gain_over_descent"],
    )
    return dict(rows=totals, passed=all(checks.values()), checks=checks,
                first_reveal=first, games=games)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    report = compare()
    if args.check:
        assert json.loads(json.dumps(report)) == read(HERE / "results.json")
        print(report["rows"], report["checks"])
    else:
        print(json.dumps(report, indent=2, allow_nan=False))
