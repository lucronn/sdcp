"""Read the two-minute finishes and verify the first changed control against the live cameras."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

from replay import read, replay

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "right-turn-clearance"))
from score import cards, inspect_race, keys_at, parsed, steering

ROLES = ("release", "trial")
COURSES = read(HERE / "courses.json")
SEEDS = {**COURSES["primary"], **COURSES["unseen"]}


def sources(root):
    for name, seed in SEEDS.items():
        yield name, name, seed, root / name
    yield "mac", "corner2", SEEDS["corner2"], root / "mac"


def scorecards(root, target):
    seen = {}
    for label, road, seed, folder in sources(root):
        for role in ROLES:
            race = folder / (road + "-" + role)
            for card, image in cards(race):
                key = card["score_crop"]
                seen.setdefault(key, image)
                assert seen[key].tobytes() == image.tobytes()
    keys = sorted(seen)
    sheet = Image.new("RGB", (800, 60 * max(1, (len(keys) + 1) // 2)), "#f7f4ed")
    draw = ImageDraw.Draw(sheet)
    for i, key in enumerate(keys):
        x, y = (i % 2) * 400, (i // 2) * 60
        draw.text(
            (x + 6, y + 8),
            key[:17],
            font=ImageFont.load_default(size=15),
            fill="#202828",
        )
        sheet.paste(seen[key], (x + 193, y + 2))
    sheet.save(target)
    print("\n".join(keys))


def native_clocks(race):
    (game,) = read(race / "gga_run_details.json")["per_game_results"]
    practice = read(race / "practice.json")
    assert game["status"] == "ok" and game["elapsed_s"] == 120
    assert (
        not practice["agent_errors"]
        and not game["action_errors"]
        and not game["dropped"]
    )
    assert not any(
        game["render_stats"].get(k)
        for k in (
            "wall_capped_s",
            "input_timeouts",
            "reader_lost",
            "observer_failures",
            "hangs",
            "relaunch_reasons",
        )
    )
    assert not any(
        game["cadence_stats"][k]
        for k in ("dropped", "refused", "replaced", "relaunches", "reloads")
    )
    turns = parsed(race, "turns.jsonl")
    assert [t["frame"] for t in turns] == list(range(4, 2400, 4))
    for a, b in zip(turns, turns[1:]):
        ack = b["previous"]
        assert ack.get("ok") is True and ack["tool"] == a["tool"]
        assert a["frame"] < ack["run_frame"] <= ack["received_frame"] <= b["frame"]
        assert not any(ack.get(k) for k in ("dropped", "replaced", "error", "notice"))
    return turns


def unchecked_keys(reply):
    tool, params = reply
    if tool == "skip":
        return [[] for _ in range(4)]
    assert tool == "sequence"
    keys = [s["keys"] for s in params["steps"] for _ in range(s["duration_frames"])]
    assert len(keys) <= 4
    return keys + [[] for _ in range(4 - len(keys))]


def replay_in_process(source, kit, race, role):
    return json.loads(
        subprocess.check_output(
            [sys.executable, Path(__file__), "--replay", source, kit, race, role]
        )
    )


def compare(label, road, seed, folder, players, kit, labels, manifest, agent):
    from race_score import read_race_score

    ids = read(HERE / "builds.json")
    h = read(folder / "host.json")
    assert (
        h["stage"]["verified_files"] == 102
        and h["stage"]["notebook"] == ids["release"]["notebook"]
    )
    if label == "mac":
        assert h["os"] == "Darwin"
    else:
        assert (h["os"], h["machine"], str(h["run"])) == (
            "Linux",
            "x86_64",
            manifest[label]["run"],
        )
    assert h["order"] == (
        ["trial", "release"]
        if list(SEEDS).index(road) % 2 == 0
        else ["release", "trial"]
    )
    races = {role: folder / (road + "-" + role) for role in ROLES}
    turns = {role: native_clocks(race) for role, race in races.items()}
    rows = {
        role: inspect_race(
            folder,
            role,
            ids[role],
            labels,
            agent,
            read_race_score,
            road=road,
            seed=seed,
        )
        for role in ROLES
    }
    assert all(
        row["complete"]
        and row["controls"] == 599
        and row["pictures"] == 2396
        and row["total"] is not None
        and row["final"] is not None
        for row in rows.values()
    )
    assert rows["release"]["layout"] == rows["trial"]["layout"]
    for role in ROLES:
        assert not replay_in_process(players / role, kit, races[role], role)[
            "differences"
        ]
    trace = replay_in_process(players / "trial", kit, races["release"], "trial")
    cameras = steering(*races.values())
    first = cameras["first_different_request"]
    first_change = None
    if first is None:
        assert not trace["differences"] and cameras["differing_pictures"] == 0
    else:
        event = trace["differences"][0]
        assert (
            event["frame"] == first
            and cameras["matched_prior_requests"] == first // 4 - 1
        )
        assert cameras["picture_at_request"] == [event["image"]] * 2
        expected = {
            role: unchecked_keys(event[key])
            for role, key in zip(ROLES, ("recorded", "replayed"), strict=True)
        }
        received = {role: keys_at(race, first) for role, race in races.items()}
        assert received == expected
        delta = next(
            i for i, (a, b) in enumerate(zip(*received.values(), strict=True)) if a != b
        )
        assert cameras["matched_prior_pictures"] >= first + 4 + delta
        a, b = rows["release"], rows["trial"]
        assert (
            a["crash_frames"]
            and a["crash_frames"][0] == b["crash_frames"][0] < first
            and a["cards"][0] == b["cards"][0]
        )
        assert any(
            event["earlier_frame"] < c["frame"] < first
            for c in trace["observed_result_cards"]
        )
        trial_turn = next(t for t in turns["trial"] if t["frame"] == first)
        assert [trial_turn["tool"], trial_turn["params"]] == event["replayed"]
        first_change = dict(**event, accepted_keys=received)
    return dict(
        seed=seed,
        host=h["os"],
        **rows,
        camera=cameras,
        first_change=first_change,
        recognized_on_release=len(trace["recognized"]),
    )


def measure(root, players, kit):
    sys.path[:0] = [str(players / "release"), str(kit)]
    import agent

    assert (
        sha256(Path(agent.__file__).read_bytes()).hexdigest()
        == read(HERE / "builds.json")["release"]["agent"]
    )
    labels = read(HERE / "score-labels.json")
    manifest = read(HERE / "archives.json")
    pairs = {
        label: compare(label, road, seed, folder, players, kit, labels, manifest, agent)
        for label, road, seed, folder in sources(root)
    }
    target = pairs["corner2"]

    def delta(pair):
        a, b = pair["release"], pair["trial"]
        return (
            b["best"] - a["best"],
            b["total"] - a["total"],
            len(a["cards"]) - len(b["cards"]),
        )

    best, total, fewer = delta(target)
    reference = pairs["width06"]
    checks = dict(
        target=fewer > 0 and max(best, total) > 0,
        clean_reference=not reference["release"]["cards"]
        and reference["camera"]["differing_requests"] == 0,
        protected=all(
            min(delta(g)) >= 0 for name, g in pairs.items() if name != "corner2"
        ),
        fresh_gain=any(
            max(delta(pairs[n])) > 0 and pairs[n]["first_change"]
            for n in COURSES["unseen"]
        ),
    )
    return dict(
        games=pairs,
        checks=checks,
        eligible_for_stock_qualification=all(checks.values()),
    )


if __name__ == "__main__":
    if sys.argv[1:2] == ["--replay"]:
        source, kit, race = map(Path, sys.argv[2:5])
        role = sys.argv[5]
        sys.path[:0] = [str(source), str(kit)]
        import agent

        assert (
            sha256(Path(agent.__file__).read_bytes()).hexdigest()
            == read(HERE / "builds.json")[role]["agent"]
        )
        print(json.dumps(replay(race, agent, role)))
    else:
        cli = argparse.ArgumentParser(description=__doc__)
        cli.add_argument("evidence", type=Path)
        cli.add_argument("--players", type=Path)
        cli.add_argument("--kit", type=Path)
        cli.add_argument("--sheet", type=Path)
        cli.add_argument("--write", action="store_true")
        args = cli.parse_args()
        if args.sheet:
            scorecards(args.evidence, args.sheet)
        else:
            result = measure(
                args.evidence.resolve(), args.players.resolve(), args.kit.resolve()
            )
            if args.write:
                (HERE / "measurements.json").write_text(
                    json.dumps(result, indent=2) + "\n"
                )
            else:
                assert read(HERE / "measurements.json") == result
            print(result["checks"])
