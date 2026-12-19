"""Join recovery moves to the delivered pictures, accepted controls and actual battle outcomes."""

from collections import Counter
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import re
from runpy import run_path
import tarfile

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "full-battles"
base = run_path(str(PREVIOUS / "verify.py"))
optics = base["picture_checks"]
PARK = [800, 853]


def read_archive(path):
    expected = json.loads((HERE / "picture-archives.json").read_bytes())[path.name]
    assert sha256(path.read_bytes()).hexdigest() == expected
    pictures = {}
    with tarfile.open(path, "r|xz") as tape:
        for member in tape:
            raw = tape.extractfile(member).read()
            key = sha256(raw).hexdigest()
            assert member.name == key + ".jpg" and key not in pictures
            pictures[key] = raw
    return pictures


def interval(turns, covered):
    first = last = None
    best = None
    for t in turns:
        if t["cave_scene"] != "battle" and t["frame"] not in covered:
            first = last = None
            continue
        if (
            last is None
            or t["grid_frames"] != last["grid_frames"]
            or t["frame"] != last["frame"] + t["grid_frames"]
            or not 0 < t["seconds"] - last["seconds"] <= 2
        ):
            first = t
        span = round(t["seconds"] - first["seconds"], 2)
        if best is None or span > best[0]:
            best = span, first, t
        last = t
    assert best is not None
    span, start, end = best
    return dict(
        seconds=span,
        start_s=start["seconds"],
        end_s=end["seconds"],
        start_frame=start["frame"],
        end_frame=end["frame"],
    )


def game(name):
    games = HERE / "games"
    record = base["read"](games / (name + ".json.gz"))
    summary = base["summarize"](
        name, games=games, identity=HERE / "identity.json", role="candidate"
    )
    pictures = read_archive(games / (name + "-pictures.tar.xz"))
    if name == "mac-repeat":
        first_pictures = read_archive(games / "mac-uncover-pictures.tar.xz")
        assert not (pictures.keys() & first_pictures.keys())
        pictures.update(first_pictures)
    turns = record["turns"]
    policy = {r["frame"]: r for r in record["policy"]}
    rows = {r["frame"]: r for r in turns}
    assert record["practice"]["game"] == "cavebots" and summary["date"] == "2026-09-06"
    assert all(a["frame"] < b["frame"] for a, b in zip(turns, turns[1:]))

    @lru_cache(maxsize=8)
    def inspect(key):
        scene, board, hud = optics["read_scene"](pictures[key])
        labels = [
            hud.crop((x, 0, x + 62, hud.height)).histogram()[255]
            for x in (14, 337, 656)
        ]
        values = [optics["read_number"](hud, x, practice=True) for x in (123, 416, 749)]
        return scene, board, labels, values

    def offer(row, step):
        data = inspect(row["image_sha256"])
        before = step["before"] or {}
        point = before.get("hover") or before.get("point")
        if before.get("action") != "inspect site" or not point:
            return None
        heading = optics["cave_tooltip"](data[1], point, (8, 34), optics["CAVE_SITE"])
        return point if heading == "site" else None

    covered, gaps = set(), []
    for turn in turns:
        if turn["cave_scene"] != "unknown":
            continue
        frame, key = turn["frame"], turn["image_sha256"]
        if key in pictures:
            scene, _, labels, _ = inspect(key)
            assert scene == "unknown"
            if sum(n >= 90 for n in labels) >= 1 and offer(turn, policy[frame]):
                covered.add(frame)
                continue
        gaps.append(frame)

    moves = []
    for i, turn in enumerate(turns):
        if (turn["tool"], turn["params"]) != ("move", {"x": PARK[0], "y": PARK[1]}):
            continue
        f, t, key = turn["frame"], turn["seconds"], turn["image_sha256"]
        step = policy[f]
        scene, board, labels, balances = inspect(key)
        point = offer(turn, step)
        assert point and point[1] + 90 >= 498
        assert step["held"]["pointer"] == [
            round(point[0] * 1600 / 960),
            round(point[1] * 900 / 540),
        ]
        assert step["before"]["frame"] < f and step["picture"] == key
        assert t - step["before"]["time"] >= 0.6
        assert step["balances"] and (
            step["balances"][-1] is None or None in step["balances"][-1]
        )
        assert scene == "unknown" or None in balances
        assert max(labels) >= 90
        event = dict(
            frame=f,
            seconds=t,
            site=step["before"]["point"],
            hover=point,
            source=key,
            labels=labels,
            recipe=optics["cave_tooltip"](
                board, point, (64, 56), optics["CAVE_RECIPES"]
            ),
            accepted=False,
            first_readable=None,
            first_matching_read=None,
        )
        prev = turn
        for later in turns[i + 1 : i + 10]:
            p = policy[later["frame"]]
            if (
                later["frame"] - prev["frame"] != later["grid_frames"]
                or not optics["applied"](
                    later["previous"], prev["tool"], prev["frame"], later["frame"]
                )
                or p["held"].get("pointer") != PARK
            ):
                break
            event["accepted"] = True
            image = later["image_sha256"]
            if image in pictures:
                observed, _, _, values = inspect(image)
                if observed == "battle" and None not in values:
                    if event["first_readable"] is None:
                        event["first_readable"] = dict(
                            frame=later["frame"],
                            seconds=later["seconds"],
                            balances=values,
                            player_balances=p["balances"][-1]
                            if p["balances"]
                            else None,
                            source=image,
                        )
                    if p["balances"] and p["balances"][-1] == values:
                        event["first_matching_read"] = dict(
                            frame=later["frame"],
                            seconds=later["seconds"],
                            balances=values,
                            source=image,
                        )
                        break
            if later["tool"] != "skip":
                break
            prev = later
        price = {"smelter": (3, 2, 5), "power": (0, 1, 6)}.get(event["recipe"])
        clear = event["first_readable"]
        event["affordable_on_clear_picture"] = None
        if price and clear:
            event["affordable_on_clear_picture"] = all(
                value >= cost
                for value, cost in zip(clear["balances"], price, strict=True)
            )
        moves.append(event)

    def balance_picture(row):
        scene, board, _, values = inspect(row["image_sha256"])
        assert scene == "battle"
        return board, values

    spending = [
        optics["payment"](s, rows, policy, balance_picture)
        for s in record["practice"]["cave_builds"]["verified"]
    ]
    cards = []
    for dialog in record["practice"]["cave_survival"]["dialogs"]:
        if dialog.get("card"):
            t = rows[dialog["frame"]]
            assert t["cave_card"] == dialog["card"] and t["image_sha256"] in pictures
            cards.append(
                dict(image=t["image_sha256"], seconds=t["seconds"], **t["cave_card"])
            )
    standard = base["survival"](record)
    assert interval(turns, set()) == standard
    extended = interval(turns, covered)
    waits = Counter(
        round(m["first_readable"]["seconds"] - m["seconds"], 2)
        for m in moves
        if m["first_readable"]
    )
    scheduled = (
        round(
            record["practice"]["minutes"]
            * 60
            * turns[0]["fps"]
            / turns[0]["grid_frames"]
        )
        - 1
    )
    grid = turns[0]["grid_frames"]
    assert all(t["grid_frames"] == grid and t["fps"] == turns[0]["fps"] for t in turns)
    missing = sorted(set(range(grid, (scheduled + 1) * grid, grid)) - rows.keys())
    assert len(missing) == scheduled - len(turns)
    assert len(missing) == record["practice"]["decision_grid"]["unobserved_points"]
    return record, dict(
        game_seconds=record["practice"]["game_s"],
        episode_wall_s=record["practice"]["rendering"]["episode_wall_s"],
        wall_allowance_s=record["practice"]["rendering"]["wall_s"],
        turns=len(turns),
        scheduled=scheduled,
        missing_frames=missing,
        errors=summary["errors"],
        digs=summary["digs"],
        payments=spending,
        q_presses=record["practice"]["cave_builds"]["q_presses"],
        final_observation=dict(
            seconds=turns[-1]["seconds"],
            scene=turns[-1]["cave_scene"],
            image=turns[-1]["image_sha256"],
        ),
        cards=cards,
        ordinary_battle=standard,
        pictured_battle=extended,
        official_score=summary["organizer_score"],
        ordinary_unknown=len(covered) + len(gaps),
        pictured_covered=len(covered),
        unreadable_frames=gaps,
        recovery_totals=dict(
            moves=len(moves),
            accepted=sum(m["accepted"] for m in moves),
            sites=sorted({tuple(m["site"]) for m in moves}),
            clear_after_seconds=[
                dict(seconds=t, count=n) for t, n in sorted(waits.items())
            ],
            matching_balances=sum(m["first_matching_read"] is not None for m in moves),
            affordable_after_clearing=sum(
                m["affordable_on_clear_picture"] is True for m in moves
            ),
        ),
        recoveries=moves,
        scene_counts=dict(Counter(t["cave_scene"] for t in turns)),
    )


def first_recovery(parent, trial, summary):
    """Require the identical opening before timing the first changed reply."""
    fork = summary["comparison"]["first_difference"]
    if not summary["recoveries"] or not fork:
        return None
    move = summary["recoveries"][0]
    if not fork["same_picture"] or fork["frame"] != move["frame"]:
        return None
    previous = [r for r in parent["turns"] if r["frame"] < fork["frame"]]
    current = [r for r in trial["turns"] if r["frame"] < fork["frame"]]
    assert (
        len(previous) == len(current) == fork["frame"] // current[0]["grid_frames"] - 1
    )
    for a, b in zip(previous, current, strict=True):
        for field in ("frame", "image_sha256", "tool", "params"):
            assert a[field] == b[field]
    assert fork["before"] == ["skip", {}] and fork["after"] == [
        "move",
        {"x": 800, "y": 853},
    ]
    assert move["accepted"]
    old_policy = {p["frame"]: p for p in parent["policy"]}
    for t in parent["turns"][len(previous) :]:
        if t["cave_scene"] == "battle":
            raw = (PREVIOUS / "pictures" / (t["image_sha256"] + ".jpg")).read_bytes()
            assert sha256(raw).hexdigest() == t["image_sha256"]
            scene, _, hud = optics["read_scene"](raw)
            values = [
                optics["read_number"](hud, x, practice=True) for x in (123, 416, 749)
            ]
            assert scene == "battle" and None not in values
            assert old_policy[t["frame"]]["balances"][-1] == values
            assert (
                move["first_matching_read"]
                and move["first_matching_read"]["balances"][2] == values[2]
            )
            return dict(
                identical_earlier_turns=len(previous),
                decision_seconds=move["seconds"],
                parent_return_seconds=t["seconds"],
                parent_image=t["image_sha256"],
                parent_wait=round(t["seconds"] - move["seconds"], 2),
                trial_wait=round(
                    move["first_matching_read"]["seconds"] - move["seconds"], 2
                ),
                stone=values[2],
            )
        assert t["cave_scene"] == "unknown" and t["tool"] == "skip"
    raise AssertionError("no clear parent picture")


def verify():
    results = {}
    for host, name in (
        ("mac", "mac-uncover"),
        ("mac_repeat", "mac-repeat"),
        ("linux", "linux-uncover"),
    ):
        record, results[host] = game(name)
        older = base["read"](
            PREVIOUS
            / "games"
            / (
                ("linux-extended-trial" if host == "linux" else "mac-trial")
                + ".json.gz"
            )
        )
        seconds = min(record["turns"][-1]["seconds"], older["turns"][-1]["seconds"])
        results[host]["compared_through"] = seconds
        results[host]["comparison"] = base["comparison"](
            older, record, max_seconds=seconds
        )
        if host != "linux":
            results[host]["first_recovery_comparison"] = first_recovery(
                older, record, results[host]
            )
        if host == "mac_repeat":
            first = base["read"](HERE / "games" / "mac-uncover.json.gz")
            results[host]["compared_with_first_run"] = base["comparison"](first, record)
    identity = json.loads((HERE / "identity.json").read_bytes())
    assert (
        sha256((HERE / "uncover.patch").read_bytes()).hexdigest() == identity["patch"]
    )
    suites = json.loads((HERE / "suites.json").read_bytes())
    assert suites["served_agent"] == identity["candidate_agent"]
    for host in ("mac", "linux"):
        log = (HERE / (host + "-suite.txt")).read_bytes()
        receipt = suites["runs"][host]
        assert sha256(log).hexdigest() == receipt["log_sha256"]
        count, duration = re.search(rb"Ran (\d+) tests in ([\d.]+)s", log).groups()
        assert (int(count), float(duration)) == (
            receipt["tests"],
            receipt["elapsed_seconds"],
        )
        assert log.rstrip().endswith(b"\nOK") and b"skipped" not in log
    parent, trial = [
        json.loads((HERE / (role + "-cases.json")).read_bytes())
        for role in ("parent", "candidate")
    ]
    assert (parent["agent"], trial["agent"]) == (
        identity["parent_agent"],
        identity["candidate_agent"],
    )
    assert parent["cases"].keys() == trial["cases"].keys() and len(trial["cases"]) == 12
    changed = [
        key for key in trial["cases"] if trial["cases"][key] != parent["cases"][key]
    ]
    assert set(changed) == {"covered_on_decision", "still_covered_after_refusal"}
    for key in changed:
        assert parent["cases"][key] == ["skip", {}] and trial["cases"][key] == [
            "move",
            {"x": PARK[0], "y": PARK[1]},
        ]
    return results


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
