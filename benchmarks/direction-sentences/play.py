"""Play one public legend case, or verify both paired recordings without starting a game."""

from argparse import ArgumentParser
from functools import partial
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
from runpy import run_path
import sys

import polars as pl


LEGENDS = {
    "walk": "Walk: press A to move left. press S to move down. press W to move up. press D to move right.",
    "numbers": "Slide: press H to move left\npress J to move down\npress K to move up\npress L to move right.",
}
# SHA-256 of the original public kit manifests with only the controls in games.json replaced.
KITS = {
    "walk": "de535b89d4bf67163bae8327eb9e517893d06ab58dc0fbc857133129261adbcc",
    "numbers": "2e90b0e8fc4cdad5d31335d381f9aeabdc4641177d496818fea5ee5bd48acf01",
}
SEEDS = {"walk": 3514915120, "numbers": 1099293764}
RUNNER = "cf45a326481190c039a6cbe49eb9fd367cbd4c9a8e0fd6d158902b06bfb0cf2d"


class Invalid(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise Invalid(message)


def manifest(value):
    return sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def runner(benchmarks):
    path = benchmarks / "unfamiliar-game-coverage/play_moves.py"
    require(sha256(path.read_bytes()).hexdigest() == RUNNER, "Changed public movement runner")
    spec = spec_from_file_location("public_moves", path)
    moves = module_from_spec(spec)
    spec.loader.exec_module(moves)
    # Both the local fixture installer and its referee call this same formatter.
    labels = {(verb, keys): case for case, (verb, keys, _, _) in moves.CASES.items()}
    moves.table = lambda verb, keys: LEGENDS[labels[verb, keys]]
    return moves


def check_player(moves, source, book, game, practice):
    restored = run_path(str(source / "notebook_imports.py"))["python_cells"]
    cells = list(restored(moves.read(book)))
    modules = {name: sha256(body).hexdigest() for name, body in cells}
    installed = game / "notebook"
    listener = moves.read(installed / "listening.json")
    require(moves.digest(book) == listener["notebook_sha256"] == practice["notebook_sha256"]
            and len(cells) == len(modules) and modules["agent.py"] == practice["source_sha256"]
            and modules == {p.name: moves.digest(p) for p in installed.glob("*.py")},
            "Notebook and recorded installation differ")
    return manifest(modules)


def check_clock(practice, official, case, seconds):
    grid = practice["decision_grid"]
    render, cadence = official["render_stats"], official["cadence_stats"]
    steps = seconds * 5 - 1
    require(practice["practice_date"] == "2030-01-13" and practice["practice_seed_salt"] == "bound-" + practice["game"]
            and practice["seed"] == official["seed"] == SEEDS[case], "Unexpected date or seed")
    require(official["status"] == "ok" and render["headless"]
            and practice["game_s"] == render["game_s"] == official["elapsed_s"] == seconds
            and practice["wall_capped_s"] is render["wall_capped_s"] is None
            and practice["last_observation_s"] == seconds - .2
            and official["picture_stats"]["drawn"] == seconds * 20
            and practice["steps"] == official["steps"] == cadence["replies"] == grid["observed_points"] == steps
            and (grid["first_frame"], grid["last_frame"], grid["grid_frames"]) == (4, steps * 4, 4)
            and grid["unobserved_points"] == grid["gaps"] == 0, "Incomplete game or decision schedule")
    for record, keys in (
        (practice, ("refused", "agent_errors", "dropped")),
        (official, ("action_errors", "dropped")),
        (official["picture_stats"], ("late",)),
        (render, ("input_timeouts", "hangs")),
        (cadence, ("refused", "replaced", "dropped", "behind", "reloads", "relaunches")),
    ):
        for key in keys:
            require(record[key] == 0, "Gateway reported " + key)
    require(not render["observer_failures"] and not render["reader_lost"], "Camera failure")


def check_receipt(previous, obs):
    frame, ack = obs["frame"], obs["last_action"]
    ran, received = ack["run_frame"], ack["received_frame"]
    require(ack["tool"] == previous["tool"] and ack["frame"] == frame and ack["ok"] is True
            and type(ran) is type(received) is int and previous["frame"] < ran <= received < frame
            and ack["error"] is None and not any(ack.get(k) for k in ("dropped", "replaced", "refused", "notice", "late")),
            f"Invalid receipt at frame {frame}")
    active = [item for item in obs["program"] if item["keys"] or item["buttons"]]
    expected = []
    if previous["tool"] == "press_key":
        expected.append(dict(keys=[previous["key"]], buttons=[], x=None, y=None, start_frame=frame, end_frame=frame + 2))
    require(active == expected, f"Wrong or queued control at frame {frame}")


def camera(game, practice, benchmarks, case, keys):
    from kaggle_evaluation.core.relay import Client

    camera_turns = run_path(str(benchmarks / "unfamiliar-paddle/camera_replay.py"))["camera_turns"]
    packets = camera_turns(game, practice["steps"], partial(Client.serialize_request, None))
    previous = None
    images = set()
    total = 0
    for frame, (row, _, obs, tools, _) in zip(range(4, practice["steps"] * 4 + 1, 4), packets, strict=True):
        if previous is None:
            first, catalog = obs["info"], tools
            require(obs["last_action"] == {} and first["controls"] == LEGENDS[case]
                    and not {"title", "game_id", "genre"}.intersection(first), "Unexpected initial briefing")
        else:
            check_receipt(previous, obs)
        require(row["frame"] == frame and row["seconds"] == frame / 20 and tools == catalog
                and row["fps"] == first["fps"] == 20 and row["grid_frames"] == first["grid_frames"] == 4
                and obs["info"] == dict(first, remaining_s=round(practice["game_s"] - frame / 20, 1))
                and [s for s, _ in obs["frames"]] == [tick / 20 for tick in range(frame - 3, frame + 1)]
                and obs["image"] == obs["frames"][-1][1] and row["image_bytes"] == len(obs["image"]),
                f"Clock, controls or JPEG mismatch at frame {frame}")
        require(row["tool"] == "skip" and row["params"] == {} and row["key"] is None
                or row["tool"] == "press_key" and row["key"] in tuple(keys.lower())
                and row["params"] == {"key": row["key"]}, f"Undocumented command at frame {frame}")
        images.update(sha256(raw).hexdigest() for _, raw in obs["frames"])
        total += row["image_bytes"]
        previous = row
    require(practice["frame_hashes"] == dict(frames=practice["steps"], jpeg_bytes=total), "Wrong picture totals")
    return dict(camera_frames=practice["steps"] * 4, unique_images=len(images), catalog=manifest(catalog),
                last_reply=previous["tool"])


def measure(moves, source, benchmarks, folder, book):
    case = folder.name
    _, keys, _, seconds = moves.CASES[case]
    game = folder / "game"
    setup = moves.read(folder / "inputs.json")
    require(manifest(setup["kit"]) == KITS[case] and setup["controls"] == LEGENDS[case],
            "Different game package or movement instruction")
    practice = moves.read(game / "practice.json")
    official, = moves.read(game / "gga_run_details.json")["per_game_results"]
    check_clock(practice, official, case, seconds)
    modules = check_player(moves, source, book, game, practice)
    gateway = pl.read_parquet(game / "submission.parquet").to_dicts()
    require(gateway == [practice["gateway_row"]] == [dict(game_id=practice["game"], score=official["normalized_score"])],
            "Gateway result differs from the practice report")
    observations = camera(game, practice, benchmarks, case, keys)
    record = moves.measure(folder, benchmarks, source)
    require(not any(record["failures"].values()) and not record["missing_frames"]
            and record["actions"].get("skip", 0) == official["cadence_stats"]["skipped"], "Inconsistent reply totals")
    record.update(observations, modules_sha256=modules, rendered=official["picture_stats"]["drawn"],
                  cadence=official["cadence_stats"])
    for name in ("submission.parquet", "notebook/listening.json"):
        record["evidence"][name] = moves.digest(game / name)
    return record


def compare(moves, args):
    public = args.runs / "bar-redraw-20261227"
    source = public / "trial/installed"
    sys.path.insert(0, str(public / "rebuilt/selected/kit"))
    report = dict(eligible=True, passed=True, reasons=[], runner=RUNNER, referee=moves.digest(Path(__file__)))
    for case in LEGENDS:
        pair = dict(eligible=True, passed=False, reasons=[])
        report[case] = pair
        for role, root, book in (("control", args.control, args.parent), ("candidate", args.output, args.notebook)):
            try:
                pair[role] = measure(moves, source, args.benchmarks, root / case, book)
            except Exception as error:
                reason = str(error) if isinstance(error, Invalid) else type(error).__name__
                pair[role] = dict(error=reason)
                pair["reasons"].append(f"{role}: {reason}")
        old, new = pair["control"], pair["candidate"]
        if not pair["reasons"]:
            if old["notebook"] == new["notebook"]:
                pair["reasons"].append("Identical notebooks")
            for key in ("seed", "browser", "kit_sha256", "catalog", "controls", "first_picture"):
                if old[key] != new[key]:
                    pair["reasons"].append("Differing " + key)
        pair["eligible"] = not pair["reasons"]
        if pair["eligible"]:
            if old["actions"] != {"skip": old["steps"]} or old["unique_images"] != 1:
                pair["reasons"].append("Control did not stall on the opening board")
            if case == "walk":
                win = new["outcome"]["win"]
                if not win or win["seconds"] > 8:
                    pair["reasons"].append("No visible warehouse win by eight seconds")
            elif new["outcome"]["move_outcomes"].get("verified", 0) < 46:
                pair["reasons"].append("Fewer than 46 verified merge moves")
        pair["passed"] = not pair["reasons"]
        report["eligible"] &= pair["eligible"]
        report["passed"] &= pair["passed"]
        report["reasons"].extend(f"{case}: {reason}" for reason in pair["reasons"])
    report["outcome"] = "qualified" if report["passed"] else "measured_miss" if report["eligible"] else "invalid"
    return report


def main():
    cli = ArgumentParser(description=__doc__)
    for name in ("runs", "benchmarks", "notebook", "output"):
        cli.add_argument(name, type=Path)
    cli.add_argument("case", choices=(*LEGENDS, "compare"))
    cli.add_argument("--control", type=Path)
    cli.add_argument("--parent", type=Path)
    args = cli.parse_args()
    if not __debug__:
        cli.error("The public referees require assertions")
    moves = runner(args.benchmarks)
    if args.case != "compare":
        if args.control or args.parent:
            cli.error("--control and --parent apply to compare only")
        args.output.mkdir(parents=True, exist_ok=True)
        moves.play(args.case, args.notebook, args.output, args.runs, args.benchmarks)
        return
    if not args.control or not args.parent:
        cli.error("compare requires --control and --parent")
    report = compare(moves, args)
    moves.write(args.output / "comparison.json", report)
    print(report["outcome"], *report["reasons"])
    raise SystemExit(0 if report["passed"] else 1 if report["eligible"] else 2)


if __name__ == "__main__":
    main()
