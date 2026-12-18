"""Replay the rendered courses and reconcile the organizer's two ordinary racing runs."""

import gzip
import json
import re
import sys
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
sys.path[:0] = [
    str(BENCH),
    str(BENCH / "four-games"),
    str(BENCH / "submission-output"),
    str(BENCH / "racing-health/courses"),
]
from fast_courses import FastCourse
from race_score import (
    RaceScores,
    read_race_score,
    read_racing_line,
    summarize_racing_line,
)
from recover_pictures import FRAMES
from road_pixels import race_colors, track_image, track_player
from submission_output import audit_file


def read(path):
    data = path.read_bytes()
    return json.loads(gzip.decompress(data) if path.suffix == ".gz" else data)


def lines(path):
    return list(map(json.loads, gzip.decompress(path.read_bytes()).splitlines()))


def picture(data):
    board = track_image(data)
    screen, score = read_race_score(board)
    if screen != "racing":
        return dict(screen=screen, score=score)
    colors = race_colors(board)
    car = track_player(colors.car, colors.filled)
    result = dict(screen=screen, score=score, stripe=read_racing_line(board))
    if car:
        x, y, fill = car
        patch = colors.filled.crop((x - 5, y - 6, x + 6, y + 7))
        row_counts = [
            patch.crop((0, row, 11, row + 1)).histogram()[255] for row in range(13)
        ]
        assert sum(row_counts) / 143 == fill
        result.update(car=[x, y], filled=sum(row_counts), rows=row_counts)
    return result


def archived_case():
    folder = BENCH / "racing-health/races/full/variant"
    turns = {r["frame"]: r for r in lines(folder / "turns.jsonl.gz")}
    timeline = []
    for frame in range(148, 169, 4):
        row = turns[frame]
        data = (folder / "opening" / f"{frame:05d}.jpg").read_bytes()
        assert sha256(data).hexdigest() == row["image_sha256"]
        sample = picture(data)
        assert (sample["score"], sample["stripe"]) == (
            row["race_score"],
            row["race_line"],
        )
        receipt = turns[frame + 4]["previous"]
        assert (
            receipt["ok"]
            and receipt["tool"] == row["tool"]
            and not receipt.get("dropped")
            and not receipt.get("error")
        )
        timeline.append(
            dict(
                frame=frame,
                photo=row["image_sha256"],
                tool=row["tool"],
                params=row["params"],
                ran_at_arrival=receipt["run_frame"],
                applied=receipt["frame"],
                **sample,
            )
        )
    assert [r["filled"] for r in timeline] == [132, 132, 132, 143, 143, 143]
    assert all(r["rows"] == [0] + [11] * 12 for r in timeline[:3])
    return timeline


def generated(ids, folder=HERE / "course-runs", *, first_seed=50021, seed_step=1223):
    outcomes = []
    total = {
        mode: dict(points=0, finishes=0, contact_frames=0, pickups=0)
        for mode in ("base", "trial")
    }
    for i in range(12):
        arms = {}
        for mode, source in (("base", "parent_agent"), ("trial", "candidate_agent")):
            data = read(folder / f"{i:02d}-{mode}.json.gz")
            assert (
                data["source"] == ids[source]
                and data["seed"] == first_seed + seed_step * i
            )
            game = FastCourse(data["seed"], False)
            game.rates = ([6, 9, 12, 15, 18, 21], [12, 15, 18, 21, 24], [6])[i % 3]
            assert game.rates == data["rates"]
            for frame, photo, tool, params, next_state in data["turns"]:
                assert frame == game.tick < 1100 and game.hp > 0
                assert sha256(game.observation().image).hexdigest() == photo
                assert tool in ("skip", "sequence")
                if tool == "sequence":
                    assert all(
                        set(s["keys"])
                        <= {"ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight"}
                        for s in params["steps"]
                    )
                game.advance(SimpleNamespace(tool=tool, params=params))
                assert [
                    game.tick,
                    game.score,
                    round(game.hp, 5),
                    game.hits,
                    game.potions,
                ] == next_state
            assert game.tick == 1100 or game.hp == 0
            arms[mode] = dict(
                points=game.score, finished=game.tick == 1100, health=round(game.hp, 2)
            )
            for field, value in (
                ("points", game.score),
                ("finishes", int(game.tick == 1100)),
                ("contact_frames", game.hits),
                ("pickups", game.potions),
            ):
                total[mode][field] += value
        outcomes.append(dict(seed=data["seed"], **arms))
    wins = sum(r["trial"]["points"] > r["base"]["points"] for r in outcomes)
    return dict(totals=total, courses=outcomes, trial_wins=wins)


def ordinary(label, ids, root=HERE / "races", *, practice_date="2026-11-03"):
    folder = root / label
    ep = read(folder / "practice.json")
    assert ep["game"] == "off_line" and ep["minutes"] == 2 and ep["game_s"] == 120
    assert (
        ep["practice_request_builder"] == "reuse-tool-catalog"
        and ep["practice_date"] == practice_date
    )
    assert (
        ep["notebook_sha256"] == ids[label]
        and ep["source_sha256"] == ids[label + "_agent"]
    )
    meta = read(folder / "entrant.json")
    assert meta["notebook"] == ids[label] and meta["agent"] == ids[label + "_agent"]
    [actual] = read(folder / "gga_run_details.json")["per_game_results"]
    assert (
        actual["game_id"] == "off_line"
        and actual["steps"] == ep["steps"]
        and actual["status"] == "ok"
    )
    assert actual["seed"] == ep["seed"] and (
        actual["action_errors"],
        actual["dropped"],
        actual["cadence_stats"]["refused"],
    ) == (0, 0, 0)
    parquet = audit_file(folder / "submission.parquet")["rows"]
    assert parquet == [
        dict(game_id="off_line", score=0.0, reading="unavailable", episode_status="ok")
    ]
    rows = lines(folder / "turns.jsonl.gz")
    clocks = lines(folder / "decision-timings.jsonl.gz")
    assert len(rows) == ep["steps"] == ep["decision_timing"]["paired_calls"]
    assert len(rows) == ep["decision_grid"]["observed_points"]
    grid = set(range(4, 2400, 4))
    frames = [r["frame"] for r in rows]
    assert frames == sorted(set(frames)) and set(frames) <= grid
    scores = RaceScores()
    for pos, (r, c) in enumerate(zip(rows, clocks, strict=True)):
        frame = r["frame"]
        assert r["seconds"] == frame / 20 and r["fps"] == 20 and r["grid_frames"] == 4
        assert (c["frame"], c["seconds"], c["relay_ms"]) == (
            frame,
            r["seconds"],
            r["relay_ms"],
        )
        assert c["ok"] and 0 <= c["agent_wall_ns"] <= r["relay_ms"] * 1e6 + 501
        if pos:
            previous = r["previous"]
            assert (
                previous["ok"]
                and not previous.get("error")
                and not previous.get("dropped")
            )
            assert (
                previous["frame"] == frame and previous["tool"] == rows[pos - 1]["tool"]
            )
        scores.observe(frame, r["race_screen"], r["race_score"])
        if r["seconds"] <= 12:
            data = (folder / "opening" / f"{frame:05d}.jpg").read_bytes()
            assert sha256(data).hexdigest() == r["image_sha256"]
            observation = picture(data)
            assert (observation["screen"], observation["score"]) == (
                r["race_screen"],
                r["race_score"],
            )
            if observation["screen"] == "racing":
                assert observation["stripe"] == r["race_line"]
    assert (
        scores.summary() == ep["racing"]
        and summarize_racing_line(rows) == ep["racing_line"]
    )
    peak = ep["practice_score"]["picture"]
    data = (folder / peak["image"]).read_bytes()
    assert (
        peak["sha256"]
        == sha256(data).hexdigest()
        == next(r["image_sha256"] for r in rows if r["frame"] == peak["frame"])
    )
    assert read_race_score(track_image(data)) == (peak["screen"], peak["score"])
    assert (
        peak["score"] == ep["racing"]["best_visible"] == ep["practice_score"]["value"]
    )
    return dict(
        points=peak["score"],
        peak_frame=peak["frame"],
        race_endings=len(ep["racing"]["completed_scores"]),
        steps=len(rows),
        missing=sorted(grid - set(frames)),
        green=ep["racing_line"]["green"],
        purple=ep["racing_line"]["purple"],
        unread=ep["racing_line"]["unread_racing"],
        seed=ep["seed"],
        layout=ep["racing_opening"]["layout_sha256"],
        errors=ep["agent_errors"] + ep["refused"] + ep["dropped"],
        wall_capped=ep["wall_capped_s"],
    ), rows


def compare_races(ids):
    race = {}
    turns = {}
    for label in ("parent", "candidate"):
        race[label], turns[label] = ordinary(label, ids)
    assert race["parent"]["seed"] == race["candidate"]["seed"]
    assert race["parent"]["layout"] == race["candidate"]["layout"]
    for label in turns:
        turns[label] = {r["frame"]: r for r in turns[label]}
    first = None
    same_prefix = True
    for frame in sorted(set(turns["parent"]) | set(turns["candidate"])):
        a, b = (turns[label].get(frame) for label in ("parent", "candidate"))
        if a is None or b is None:
            same_prefix = False
            continue
        same_prefix &= a["image_sha256"] == b["image_sha256"]
        if (a["tool"], a["params"]) != (b["tool"], b["params"]):
            first = dict(
                frame=frame,
                identical_prefix=bool(same_prefix),
                equal_picture=a["image_sha256"] == b["image_sha256"],
            )
            for label, row in (("parent", a), ("candidate", b)):
                observed = turns[label]
                after = next(observed[t] for t in sorted(observed) if t > frame)
                first[label] = dict(
                    photo=row["image_sha256"],
                    tool=row["tool"],
                    params=row["params"],
                    score=row["race_score"],
                    ran_at_arrival=after["previous"]["run_frame"],
                    applied=after["previous"]["frame"],
                    confirmed=after["previous"]["ok"],
                )
            break
    times = {}
    for frame in sorted({148, 160, 168, *FRAMES}):
        readings = {}
        for label in turns:
            row = turns[label][frame]
            if frame <= 240:
                path = HERE / "races" / label / "opening" / f"{frame:05d}.jpg"
            else:
                path = HERE / "turning-points" / label / f"{frame:05d}.jpg"
            readings[label] = dict(score=row["race_score"], stripe=row["race_line"])
            original = path.read_bytes()
            assert sha256(original).hexdigest() == row["image_sha256"]
            observation = picture(original)
            assert (observation["score"], observation["stripe"]) == (
                row["race_score"],
                row["race_line"],
            )
            readings[label]["verified_picture"] = str(path.relative_to(HERE))
        times[str(frame / 20)] = readings
    entrants = [
        read(HERE / "races" / name / "entrant.json") for name in ("parent", "candidate")
    ]
    assert (
        0
        < entrants[0]["ready_ns"]
        < entrants[0]["end_ns"]
        < entrants[1]["ready_ns"]
        < entrants[1]["end_ns"]
    )
    return dict(**race, first_change=first, timeline=times)


def checked_suites(ids):
    results = {}
    for host in ("mac", "linux", "reserve-controls"):
        filename = (
            "reserve-controls.log"
            if host == "reserve-controls"
            else f"{host}-suite.log"
        )
        log = (HERE / filename).read_text()
        assert log.rstrip().endswith("OK")
        if host != "reserve-controls":
            assert (
                log.splitlines()[0]
                == f"Tested candidate {ids['candidate']} agent {ids['candidate_agent']}"
            )
        [count] = re.findall(r"^Ran (\d+) tests? in ", log, re.MULTILINE)
        results[host] = int(count)
    return results


def report():
    ids = read(HERE / "identity.json")
    assert sha256((HERE / "reserve.patch").read_bytes()).hexdigest() == ids["patch"]
    courses = generated(ids)
    race = compare_races(ids)
    a, b = (race[k] for k in ("parent", "candidate"))
    ca, cb = (courses["totals"][k] for k in ("base", "trial"))
    winner = (
        b["points"] > a["points"]
        and b["race_endings"] <= a["race_endings"]
        and a["errors"] == b["errors"] == 0
        and a["wall_capped"] is None
        and b["wall_capped"] is None
        and cb["points"] > ca["points"]
        and cb["finishes"] >= ca["finishes"]
    )
    selection = read(HERE / "registries.json")
    for host in ("mac", "linux"):
        assert selection[host]["notebook"] == ids["parent"]
        assert selection[host]["target"] == f"by-sha256/{ids['parent']}.ipynb"
        assert selection[host]["selected_modules"]["agent.py"] == ids["parent_agent"]
    assert not winner
    return dict(
        source=ids["candidate"],
        archived_example=archived_case(),
        organizer=race,
        generated=courses,
        qualifies_for_four_games=winner,
        tests=checked_suites(ids),
        selected={host: record["notebook"] for host, record in selection.items()},
    )


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
