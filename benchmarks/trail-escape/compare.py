"""Check two ten-minute organizer recordings and apply the registered trail criteria."""

from argparse import ArgumentParser
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import re
from zlib import crc32


PARENT = "1aec10957607c7bc8f787921c2f77f080beee3d32af9c5b80fd7a3b145719417"
READER = "d3f8ad7dfef681ed0ad76d4cad056ce3b98719baeaa9cc1293b8339e5d86c3df"
CELLS = "bad891f84a8d1cefef1fa8b272dddc952ea4c70feec6ae5f7c219f2afa7710c7"
SDK = "7d89074041d87269db9b5d98b4df0aaa78cb2bb8a329134b90765a6d150e4b7d"
ORGANIZER = "80bbdaa891d7ca848bff91bf5ce28114f054a7b2f850be286e48542711d86a80"
ASSET = "808a2772e668cd9fc5d837317417c4da0c0bc67a303b664c14a2959d2ffa7746"
GAMES = "ecd8fdb25f4b38394a67acd6f7233975070aad0f4b9a5cbca74e218da2d62fa8"
DATES = {"field_a": "2026-12-19", "field_b": "2026-12-21"}
FILES = ("practice.json", "turns.jsonl", "pictures.json", "camera-requests.jsonl",
         "gga_run_details.json", "submission.parquet")


class Invalid(ValueError):
    pass


def require(condition, reason):
    if not condition:
        raise Invalid(reason)


def digest(data):
    return sha256(data).hexdigest()


def manifest(value):
    return digest(json.dumps(value, sort_keys=True).encode())


def module(path, expected):
    require(digest(path.read_bytes()) == expected, f"Changed scorer dependency {path.name}")
    spec = spec_from_file_location(path.stem, path)
    result = module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def fixture(kit):
    files = {str(p.relative_to(kit)): digest(p.read_bytes()) for root in ("gga", "kaggle_evaluation")
             for p in (kit / root).rglob("*") if p.is_file() and "__pycache__" not in p.parts}
    sources = {key: value for key, value in files.items() if key.endswith(".py")}
    require(manifest(files) == ORGANIZER and manifest(sources) == SDK, "Different organizer source manifest")
    raw = (kit / "games.json").read_bytes()
    require(digest(raw) == GAMES and digest((kit / "assets/field.html").read_bytes()) == ASSET,
            "Different kit-steer briefing or game asset")
    return json.loads(raw)["games"]


def player(book, folder, cells):
    payload = book.read_bytes()
    notebook = json.loads(payload)
    pin = digest(payload)
    installed = folder / "notebook"
    listener = json.loads((installed / "listening.json").read_bytes())
    require(listener["notebook_sha256"] == pin, "Recorded listener served a different notebook")
    expected = {name: digest(data) for name, data in cells.python_cells(notebook)}
    actual = {p.name: digest(p.read_bytes()) for p in installed.glob("*.py")}
    require(expected == actual, "Installed Python modules differ from the supplied notebook")
    trail, = [cell for cell in notebook["cells"] if cell["id"] == "growing-trail"]
    require("".join(trail["source"]).startswith("%%writefile growing_trail.py\n"), "Missing trail source")
    del trail["source"]
    return dict(notebook=pin, agent=actual["agent.py"], growing_trail=actual["growing_trail.py"],
                modules=len(actual), modules_sha256=manifest(actual), outside_trail_sha256=manifest(notebook))


def clock(run, official):
    field = run["game"]
    require(field in DATES and run["practice_date"] == DATES[field], "Unexpected board or date")
    require(run.get("practice_seed_salt", "gga-v1") == "gga-v1"
            and run["seed"] == official["seed"] == crc32(f"gga-v1:{field}".encode()), "Wrong seed")
    render, cadence = official["render_stats"], official["cadence_stats"]
    grid = run["decision_grid"]
    require(run["minutes"] == 10 and run["game_s"] == official["elapsed_s"] == render["game_s"] == 600
            and run["wall_capped_s"] is render["wall_capped_s"] is None and render["headless"]
            and official["picture_stats"]["drawn"] == 12000 and run["last_observation_s"] == 599.8
            and run["steps"] == official["steps"] == cadence["replies"] == grid["observed_points"] == 2999
            and (grid["first_frame"], grid["last_frame"], grid["grid_frames"]) == (4, 11996, 4)
            and grid["unobserved_points"] == grid["gaps"] == 0, "Incomplete ten-minute game")
    for record, keys in (
        (run, ("refused", "dropped", "agent_errors")),
        (official, ("action_errors", "dropped")),
        (render, ("input_timeouts", "hangs")),
        (cadence, ("refused", "replaced", "dropped", "reloads", "relaunches")),
    ):
        require(all(record[k] == 0 for k in keys), "Organizer or input failure")
    return dict(game=field, date=DATES[field], seed=run["seed"], salt="gga-v1", seconds=600,
                rendered=12000, browser=render["browser"], renderer=render["gl_renderer"])


def check_turns(rows, packets, run):
    require([r["frame"] for r in rows] == list(range(4, 12000, 4)), "Missing scheduled decision")
    require(rows[0]["previous"] == {} and run["frame_hashes"] == {
        "frames": len(rows), "jpeg_bytes": sum(r["image_bytes"] for r in rows)
    }, "Invalid first receipt or picture totals")
    timeline = {}
    for i, (row, packet) in enumerate(zip(rows, packets, strict=True)):
        f = row["frame"]
        require(row["fps"] == 20 and row["grid_frames"] == 4 and packet["frame"] == f
                and row["seconds"] == packet["seconds"] == f / 20 and not row.get("agent_error")
                and packet["image"] == row["image_sha256"] == packet["recent"][-1][1],
                f"Clock or camera mismatch at {f}")
        require(row["tool"] == "skip" and row["key"] is None and row["params"] == {}
                or row["tool"] == "press_key" and row["params"] == {"key": row["key"]}
                and row["key"] in ("ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight"),
                f"Undocumented command at {f}")
        if i:
            ack = row["previous"]
            require(ack["tool"] == rows[i-1]["tool"] and ack["frame"] == f and ack["ok"] is True
                    and f-4 <= ack["run_frame"] <= ack["received_frame"] < f
                    and not any(ack.get(k) for k in ("error", "refused", "dropped", "replaced", "notice")),
                    f"Missing or failed receipt at {f}")
        for tick, (seconds, key) in zip(range(f-3, f+1), packet["recent"], strict=True):
            require(seconds == tick / 20 and re.fullmatch("[0-9a-f]{64}", key),
                    f"Invalid camera sample at {tick}")
            timeline[tick] = key
    return timeline


def check_requests(data, rows, packets, game):
    first = packets[0]["info"]
    require([first["width"], first["height"]] == game["viewport"]
            and first["description"] == game["description"] and first["controls"] == game["controls"]
            and not {"title", "game_id", "genre"}.intersection(first), "Wrong viewport or controls")
    catalog = None
    for row, request in zip(rows, map(json.loads, data.splitlines()), strict=True):
        fields = request["fields"]
        f = row["frame"]
        info = fields["info"]
        require(request["frame"] == f and fields["last_action"] == row["previous"]
                and info == dict(first, remaining_s=info["remaining_s"])
                and abs(info["remaining_s"] - (600 - f / 20)) < .0001
                and info["fps"] == 20 and info["grid_frames"] == 4, f"Changed camera request at {f}")
        if "tools" in request:
            current = manifest(request["tools"])
            require(catalog is None or current == catalog, f"Changed tool catalog at {f}")
            catalog = current
        require(catalog is not None, "Missing initial tool catalog")
    return catalog


def measure(folder, identity, games, reader):
    files = {name: (folder / name).read_bytes() for name in FILES}
    evidence = {name: digest(data) for name, data in files.items()}
    run = json.loads(files["practice.json"])
    official, = json.loads(files["gga_run_details.json"])["per_game_results"]
    settings = clock(run, official)
    require(run["notebook_sha256"] == identity["notebook"] and run["source_sha256"] == identity["agent"],
            "Practice and installed source disagree")
    game = games[run["game"]]
    rows = list(map(json.loads, files["turns.jsonl"].splitlines()))
    packets = json.loads(files["pictures.json"])
    timeline = check_turns(rows, packets, run)
    catalog = check_requests(files["camera-requests.jsonl"], rows, packets, game)
    settings.update(viewport=game["viewport"], controls=game["controls"], tools_sha256=catalog)
    # Adapt the live listener and checked installed modules to the published archive reader.
    files["served.json"] = json.dumps(identity).encode()
    for key in set(timeline.values()):
        name = f"pictures/{key}.jpg"
        files[name] = (folder / name).read_bytes()
    require(all(len(files[f"pictures/{r['image_sha256']}.jpg"]) == r["image_bytes"] for r in rows),
            "Camera byte count mismatch")
    try:
        result = reader.measure_run(files, identity["notebook"], run["game"], game["viewport"],
                                    settings["date"], 600, game["description"], game["controls"], True)
    except reader.pl.exceptions.PolarsError as error:
        raise Invalid("Unreadable organizer submission row") from error
    result.update(settings=settings, installed=identity, receipts=len(rows)-1, evidence=evidence)
    return result, rows, timeline


def following(folder, result, rows, timeline, index, reader):
    """Read both sides of the fork at the original four-frame decision cadence."""
    row = rows[index]
    frame = row["frame"]
    poses = []
    previous = None
    for tick in range(max(4, frame-8), min(frame+24, 11996)+1, 4):
        key = timeline[tick]
        jpeg = (folder / "pictures" / (key + ".jpg")).read_bytes()
        require(digest(jpeg) == key, "Picture changed while scoring")
        body, food = reader.board(jpeg, result["settings"]["viewport"])
        entered = body - previous if previous else set()
        head = next(iter(entered)) if len(entered) == 1 else None
        poses.append(dict(frame=tick, sha256=key, length=len(body), new_head=head, food=food))
        previous = body
    receipt = rows[index+1]["previous"] if index+1 < len(rows) else None
    return dict(tool=row["tool"], params=row["params"], receipt=receipt, poses=poses,
                next_reset=next((e for e in result["resets"] if e["frame"] > frame), None),
                next_pickup=next((e for e in result["events"] if e["frame"] > frame), None))


def prefix(control, trial, before, after, left, right):
    require(control["settings"] == trial["settings"] and control["opening"] == trial["opening"],
            "Different seed, browser, date, controls or starting pictures")
    change = next((i for i, (a, b) in enumerate(zip(before, after, strict=True))
                   if (a["tool"], a["params"]) != (b["tool"], b["params"])), None)
    picture = next((t for t in left if left[t] != right[t]), None)
    frame = None if change is None else before[change]["frame"]
    require(picture is None or frame is not None and picture > frame,
            f"Pictures differ at frame {picture} before matching actions end")
    return change, dict(matching_actions=len(before) if change is None else change,
                        matching_pictures=len(left) if picture is None else picture-1,
                        first_changed_action=frame, first_changed_picture=picture,
                        shared_picture=left[frame] if frame else None)


def decision(control, trial):
    wide = control["settings"]["game"] == "field_a"
    delta = {k: trial[k] - control[k] for k in ("pickups", "maximum_body", "pictured_resets")}
    minimum = (9 * control["pickups"] + 9) // 10
    limit = control["pictured_resets"] - int(wide)
    criteria = dict(resets=trial["pictured_resets"] <= limit, maximum_body=delta["maximum_body"] >= 0,
                    pickups=trial["pickups"] >= minimum)
    reasons = []
    if not criteria["resets"]:
        reasons.append("Wide requires fewer resets." if wide else "Tall allows no additional resets.")
    if not criteria["maximum_body"]:
        reasons.append(f"The maximum visible length fell by {-delta['maximum_body']}.")
    if not criteria["pickups"]:
        reasons.append(f"The trial collected {trial['pickups']} food items and needed at least {minimum}.")
    return dict(eligible=True, passed=all(criteria.values()), board="wide" if wide else "tall",
                tie=not any(delta.values()), delta=delta, criteria=criteria, reasons=reasons,
                minimum_pickups=minimum, maximum_resets=limit)


def compare(args, report):
    require(__debug__, "The published picture reader requires Python assertions")
    reader = module(args.benchmarks / "growing-trail/measure_trail.py", READER)
    cells = module(args.benchmarks / "submission-output/compact-policy-sources/notebook_imports.py", CELLS)
    games = fixture(args.kit)
    report["inputs"] = dict(organizer=ORGANIZER, python_sources=SDK, asset=ASSET, games=GAMES,
                            reader=READER, notebook_imports=CELLS)
    parent = player(args.parent_book, args.control, cells)
    candidate = player(args.trial_book, args.trial, cells)
    require(parent["notebook"] == PARENT and candidate["growing_trail"] != parent["growing_trail"]
            and candidate["outside_trail_sha256"] == parent["outside_trail_sha256"],
            "Expected the selected notebook and an isolated change to the trail module")
    control, before, left = measure(args.control, parent, games, reader)
    report["control"] = control
    trial, after, right = measure(args.trial, candidate, games, reader)
    report["trial"] = trial
    change, report["prefix"] = prefix(control, trial, before, after, left, right)
    if change is not None:
        report["fork"] = dict(control=following(args.control, control, before, left, change, reader),
                              trial=following(args.trial, trial, after, right, change, reader))
    report.update(decision(control, trial))


def main():
    parser = ArgumentParser(description=__doc__)
    for name in ("benchmarks", "kit", "parent_book", "trial_book", "control", "trial", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    report = dict(eligible=False, passed=False, scorer_sha256=digest(Path(__file__).read_bytes()))
    try:
        compare(args, report)
    except Invalid as error:
        report["reasons"] = [str(error)]
    except AssertionError:
        report["reasons"] = ["Published picture, identity or organizer row check failed"]
    except (ImportError, OSError, KeyError, IndexError, ValueError, TypeError) as error:
        report["reasons"] = [f"Missing or inconsistent evidence ({type(error).__name__})"]
    report["outcome"] = "invalid"
    if report["eligible"]:
        report["outcome"] = "qualified" if report["passed"] else "measured_miss"
    with args.output.open("x") as out:
        print(json.dumps(report, indent=2), file=out)
    summary = {k: v for k, v in report.items() if k not in ("inputs", "fork", "control", "trial")}
    for role in ("control", "trial"):
        if role in report:
            summary[role] = {k: report[role][k] for k in ("pickups", "maximum_body", "pictured_resets")}
    print(json.dumps(summary))
    if not report["eligible"]:
        return 2
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
