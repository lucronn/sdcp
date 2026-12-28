"""Run one offline disc practice game or recheck its original pictures and inputs."""

from argparse import ArgumentParser
from base64 import b64decode
from functools import partial
from hashlib import sha256
from itertools import groupby
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
from zlib import crc32, decompress

import polars as pl


CASES = {
    "full": ("2027-02-19", "discs-feb19-second", 3836858843),
    "original": ("2026-12-23", "discs-dec23-wide", 2321638015),
    "fresh": ("2026-12-23", "discs-fixed-fresh-1", 3784065049),
    "holdout1": ("2026-12-23", "discs-dec28-a", 4275119904),
    "holdout2": ("2026-12-23", "discs-dec28-b", 1731412257),
}
PUBLIC = {
    "disc-placement/assess.py": "eed4acab628ea96e46c488a14a3d6dd457de25286538292b6be93c15df252a2e",
    "disc-placement/fixed-depth/review.py": "99bc338f4f01ac9655694b7c3e25a579bc3c4a6d32df60bf73c646d19d4a1b85",
    "disc-placement/courses.json": "e6fcf644f2ac774defbf34d6ba81b7c3334cd38bea5054df66d2ef00296e49a9",
    "unfamiliar-paddle/play.py": "ec4b4069eff548521129b7c794bd7175d16b86e2646fb950eaa95e13f1c68cee",
    "unfamiliar-paddle/camera_replay.py": "d7fad3b1fa0668f5fcf3e0b5ab4fa9c52e06dd732ac71c937933617c84fa5fdb",
}
LEDGERS = ("turns.jsonl", "pictures.json", "practice.json", "gga_run_details.json", "submission.parquet")
# These three recordings predate the request ledger. They can test the referee
# but cannot qualify a newly played game.
ARCHIVES = {
    "full": "c62c150cc633fe8af2e9bf786e3d3a14fa8cdc390bc77c1521fb77f494ae660c",
    "original": "50b1ff51f1452df4e0f6def09b9376cb92b7cb5f89049d2eb10863c030bb2ab4",
    "fresh": "c090d82bd1dcee8a3d9fde249f5a22bce9677e2b1f39cd8fab8f7aa8b9791001",
}
OPENING = "." * 27 + "WB......BW" + "." * 27


class Invalid(ValueError):
    pass


def require(condition, reason):
    if not condition:
        raise Invalid(reason)


def read(path):
    return json.loads(path.read_bytes())


def write(path, value):
    encoded = json.dumps(value, indent=2, allow_nan=False) + "\n"
    with path.open("x") as stream:
        stream.write(encoded)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def manifest(value):
    return sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def native_sources(book):
    """Decode the two source payloads without executing notebook code."""
    cell, = [c for c in book["cells"] if c.get("id") == "native-helpers"]
    lines = "".join(cell["source"]).splitlines()

    def payload(prefix):
        line, = [row for row in lines if row.startswith(prefix)]
        encoded = line.split("base64.b64decode('", 1)[1].split("'", 1)[0]
        return decompress(b64decode(encoded, validate=True))

    sources = json.loads(payload("native_sources = "))
    sources["disc_search_v1.so"] = payload("native_sources['disc_search_v1.so'] = ").decode()
    require(len(sources) == 8, "Unexpected native helper set")
    return {name: sha256(body.encode()).hexdigest() for name, body in sources.items()}


def fixture(args):
    for name, pin in PUBLIC.items():
        require(digest(args.benchmarks / name) == pin, "Changed public dependency " + name)
    source = args.runs / "bar-redraw-20261227/trial/installed"
    if args.case == "full":
        kit = args.runs / "disc-placement-20261223/kit-full"
        kind, archive, size = "transfer", "transfer.tar.gz", [1000, 900]
    else:
        kit = args.runs / "reversi-independent-opponent-20261223/organizer"
        kind, archive, size = "fixed_depth", "fixed.tar.gz", [900, 820]
    course = read(args.benchmarks / "disc-placement/courses.json")[kind]
    registry = read(kit / "games.json")
    game = registry["games"]["placement"]
    require(digest(kit.parent / archive) == course["sha256"] and registry["default_viewport"] == size
            and game["controls"] == course["controls"] and game["description"] == course["description"],
            "Wrong registered course or viewport")
    sdk = manifest({str(p.relative_to(kit)): digest(p) for root in ("gga", "kaggle_evaluation")
                    for p in (kit / root).rglob("*.py")})
    require(sdk == "7d89074041d87269db9b5d98b4df0aaa78cb2bb8a329134b90765a6d150e4b7d",
            "Changed organizer SDK")
    day, salt, seed = CASES[args.case]
    require(crc32(f"{salt}:placement".encode()) == seed, "Inconsistent seed")
    cells = run_path(str(source / "notebook_imports.py"))["python_cells"]
    book = read(args.notebook)
    emitted = list(cells(book))
    modules = {name: sha256(raw).hexdigest() for name, raw in emitted}
    require(len(modules) == len(emitted) and "agent.py" in modules, "Invalid notebook module list")
    helpers = {} if args.archive else native_sources(book)
    if not args.archive:
        require(len(modules) == 34 and "disc_board.py" in modules, "Expected the packaged disc player")
    inputs = dict(case=args.case, notebook=digest(args.notebook), agent=modules["agent.py"],
                  modules_sha256=manifest(modules), native_sources=helpers, date=day, salt=salt, seed=seed, viewport=size,
                  description=game["description"], controls=game["controls"], revision=course["revision"],
                  archive=course["sha256"], registry=digest(kit / "games.json"), sdk=sdk,
                  practice=digest(source / "practice_notebook.py"), public=PUBLIC)
    return source, kit, inputs


def check_clock(game, inputs, practice, official):
    render, cadence = official["render_stats"], official["cadence_stats"]
    grid = practice["decision_grid"]
    require(official["status"] == "ok" and official["game_id"] == practice["game"] == "placement"
            and practice["practice_date"] == inputs["date"] and practice["practice_seed_salt"] == inputs["salt"]
            and practice["seed"] == official["seed"] == inputs["seed"], "Mismatched course, seed or status")
    require(practice["minutes"] == 1 and practice["game_s"] == official["elapsed_s"] == render["game_s"] == 60
            and practice["wall_capped_s"] is render["wall_capped_s"] is None and render["headless"]
            and official["picture_stats"]["drawn"] == 1200 and practice["last_observation_s"] == 59.8
            and practice["steps"] == official["steps"] == cadence["replies"] == grid["observed_points"] == 299
            and (grid["grid_frames"], grid["first_frame"], grid["last_frame"]) == (4, 4, 1196)
            and grid["gaps"] == grid["unobserved_points"] == 0, "Incomplete 60-second schedule")
    for record, fields in (
        (practice, ("agent_errors", "refused", "dropped")), (official, ("action_errors", "dropped")),
        (cadence, ("refused", "dropped", "replaced", "behind", "relaunches", "reloads")),
        (render, ("hangs", "input_timeouts")), (official["picture_stats"], ("late",)),
    ):
        for field in fields:
            require(record[field] == 0, "Organizer reported " + field)
    require(not render["reader_lost"] and not render["observer_failures"], "Camera failure")
    require(pl.read_parquet(game / "submission.parquet").to_dicts() == [practice["gateway_row"]]
            == [dict(game_id="placement", score=official["normalized_score"])], "Different gateway receipt")
    installed = game / "notebook"
    require(read(installed / "listening.json")["notebook_sha256"] == practice["notebook_sha256"] == inputs["notebook"]
            and inputs["agent"] == practice["source_sha256"]
            and manifest({p.name: digest(p) for p in installed.glob("*.py")}) == inputs["modules_sha256"],
            "Served notebook or installed files differ")


def check_turns(inputs, turns, packets, practice, cadence):
    require(len(turns) == len(packets) == 299 and turns[0]["previous"] == {}, "Missing turn or opening receipt")
    first = packets[0]["info"]
    require([first["width"], first["height"]] == inputs["viewport"] and first["controls"] == inputs["controls"]
            and first["description"] == inputs["description"] and first["fps"] == 20 and first["grid_frames"] == 4
            and not {"title", "game_id", "genre"}.intersection(first), "Unexpected camera briefing")
    images = {}
    for i, (turn, packet) in enumerate(zip(turns, packets, strict=True)):
        f = 4 * (i + 1)
        require(turn["frame"] == packet["frame"] == f and turn["seconds"] == packet["seconds"] == f / 20
                and turn["fps"] == 20 and turn["grid_frames"] == 4 and not turn.get("agent_error")
                and turn["image_sha256"] == packet["image"] == packet["recent"][-1][1]
                and [t for t, _ in packet["recent"]] == [n / 20 for n in range(f - 3, f + 1)],
                f"Incorrect camera or clock at frame {f}")
        for tick, (_, key) in enumerate(packet["recent"], f - 3):
            images[tick] = key
        require(0 <= turn["relay_ms"] < 200, f"Late or invalid reply at frame {f}")
        params = turn["params"]
        require(turn["key"] is None and (turn["tool"] == "skip" and params == {}
                or turn["tool"] == "click" and set(params) == {"x", "y"}
                and type(params["x"]) is type(params["y"]) is int
                and 0 <= params["x"] < first["width"] and 0 <= params["y"] < first["height"]),
                f"Invalid reply at frame {f}")
        if i:
            prev, ack, held = turns[i - 1], turn["previous"], packet["held"]
            ran, received = ack["run_frame"], ack["received_frame"]
            # The SDK counts arrival at the later of actual and full-speed progress.
            # Its effect is on the first grid point strictly after that counted frame.
            require(ack["ok"] is True and ack["frame"] == f and ack["tool"] == prev["tool"]
                    and type(ran) is type(received) is int and f - 4 <= ran <= received < f
                    and ack["error"] is None and not any(ack.get(k) for k in ("replaced", "notice", "dropped", "refused")),
                    f"Failed or late feedback at frame {f}")
            click = prev["tool"] == "click"
            require(not held["keys"] and held["buttons"] == (["left"] if click else [])
                    and (not click or held["pointer"] == [prev["params"]["x"], prev["params"]["y"]]),
                    f"Physical input mismatch at frame {f}")
    require(turns[-1]["tool"] == "skip" and cadence["skipped"] == sum(t["tool"] == "skip" for t in turns),
            "Missing final click receipt or inconsistent skips")
    require(practice["frame_hashes"] == dict(frames=299, jpeg_bytes=sum(t["image_bytes"] for t in turns)),
            "Incorrect decision image totals")
    return images


def check_wire(benchmarks, kit, game, first):
    sys.path.insert(0, str(kit))
    from kaggle_evaluation.core.relay import Client

    reader = run_path(str(benchmarks / "unfamiliar-paddle/camera_replay.py"))["camera_turns"]
    calls = reader(game, 299, partial(Client.serialize_request, None))
    for f, (row, _, obs, _, _) in zip(range(4, 1200, 4), calls, strict=True):
        require(row["image_bytes"] == len(obs["image"])
                and obs["info"] == dict(first, remaining_s=round(60 - f / 20, 1)),
                f"Camera request changed at frame {f}")


def trace(card, images, moves, cells, game, turns):
    """Apply the independent legal moves in order and compare every affected square."""
    board, side = card["first"]["board"], "B"
    require(board == OPENING and not card["unreconciled_frames"], "Unreadable opening or unresolved position")
    clicks = iter(card["black_clicks"])
    history, passes = [], []
    for frame, group in groupby(card["verified_moves"], key=lambda item: item["pictured_frame"]):
        for event in group:
            if not moves(board, side):
                passes.append(dict(side=side, after_frame=history[-1]["pictured_frame"], before_frame=frame))
                side = "W" if side == "B" else "B"
            legal = moves(board, side)
            cell = event["cell"]
            require(side == event["side"] and cell in legal, f"Illegal transition at frame {frame}")
            after = legal[cell]
            flips = [i for i in range(64) if i != cell and board[i] != after[i]]
            item = dict(event, flips=flips, board=after, image=images[frame])
            if side == "B":
                click = next(clicks, None)
                require(click and click["legal"] and click["cell"] == cell and click["frame"] + 4 <= frame
                        and (not history or history[-1]["pictured_frame"] <= click["frame"]),
                        f"Unmatched black placement at frame {frame}")
                receipt = turns[click["frame"] // 4]["previous"]
                item.update(request=click["frame"], delivered=receipt["run_frame"],
                            received=receipt["received_frame"], acknowledged=receipt["frame"])
            history.append(item)
            board, side = after, "W" if side == "B" else "B"
        raw = (game / "pictures" / (images[frame] + ".jpg")).read_bytes()
        require(board == cells(raw, card["review_grid"]), f"Flip mismatch at frame {frame}")
    require(next(clicks, None) is None and card["visibly_confirmed_clicks"] == [c["frame"] for c in card["black_clicks"]]
            and card["last"]["board"] == board, "Unconfirmed click or final board")
    require(card["terminal"] == (not moves(board, "B") and not moves(board, "W")), "Terminal status mismatch")
    return history, passes


def check(game, inputs, benchmarks, kit, *, archived=False):
    evidence = {name: digest(game / name) for name in LEDGERS}
    if archived:
        require(manifest(evidence) == ARCHIVES.get(inputs["case"]), "Unrecognized historical recording")
    else:
        evidence["camera-requests.jsonl"] = digest(game / "camera-requests.jsonl")
    practice = read(game / "practice.json")
    official, = read(game / "gga_run_details.json")["per_game_results"]
    check_clock(game, inputs, practice, official)
    turns = list(map(json.loads, (game / "turns.jsonl").read_bytes().splitlines()))
    packets = read(game / "pictures.json")
    images = check_turns(inputs, turns, packets, practice, official["cadence_stats"])
    helpers = {p.name: digest(p) for p in (game / "notebook").glob("*.so") if p.stat().st_size}
    if not archived:
        require(helpers.keys() == inputs["native_sources"].keys(), "Missing or unexpected native helper")
        check_wire(benchmarks, kit, game, packets[0]["info"])
    review = run_path(str(benchmarks / "disc-placement/fixed-depth/review.py"))
    from assess import cells, moves

    course = "full_window" if inputs["case"] == "full" else "fixed_depth"
    grid = review["camera_grid"](game, course)
    card = review["assess_run"](game, inputs, grid)
    card["review_grid"] = list(grid)
    history, passes = trace(card, images, moves, cells, game, turns)
    counts = card["last_visible_count"]
    margin = counts["black"] - counts["white"]
    reasons = [] if card["terminal"] else ["Game did not reach a terminal board"]
    card.update(case=inputs["case"], inputs=inputs, evidence=evidence, helpers=helpers, history=history, passes=passes,
                margin=margin, win=card["terminal"] and margin > 0, rendered=official["picture_stats"]["drawn"],
                max_reply_ms=max(t["relay_ms"] for t in turns), relay_ms=[t["relay_ms"] for t in turns],
                cadence=official["cadence_stats"], archived=archived, verified_requests=0 if archived else 299,
                eligible=not archived, passed=not archived and not reasons, reasons=reasons)
    return card


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=("play", "check"))
    for key in ("runs", "benchmarks", "notebook", "output"):
        cli.add_argument(key, type=lambda value: Path(value).resolve())
    cli.add_argument("case", choices=CASES)
    cli.add_argument("--archive", action="store_true", help="Check an original pre-request recording at OUTPUT")
    args = cli.parse_args()
    if not __debug__ or args.archive and args.mode != "check":
        cli.error("Enable assertions and use --archive only with check")
    source, kit, inputs = fixture(args)
    folder = args.output / args.case
    game = args.output if args.archive else folder / "game"
    if args.mode == "play":
        folder.mkdir(parents=True)
        write(folder / "inputs.json", inputs)
    elif not args.archive:
        require(read(folder / "inputs.json") == inputs, "Recorded inputs differ")
    try:
        if args.mode == "play":
            with (folder / "game.log").open("x") as log:
                subprocess.run([sys.executable, "-B", args.benchmarks / "unfamiliar-paddle/play.py",
                                source, kit, args.notebook, game, "placement", "--minutes", "1",
                                "--day", inputs["date"], "--seed-salt", inputs["salt"]],
                               stdout=log, stderr=subprocess.STDOUT, check=True)
        result = check(game, inputs, args.benchmarks, kit, archived=args.archive)
    except Exception as exc:
        message = str(exc) if isinstance(exc, Invalid) else type(exc).__name__
        result = dict(case=args.case, inputs=inputs, eligible=False, passed=False, reasons=[message])
    if not args.archive:
        output = folder / "result.json"
        if output.exists():
            require(read(output) == result, "Recheck differs from the saved result")
        else:
            write(output, result)
    print(args.case, result.get("last_visible_count"), result.get("max_reply_ms"), result["reasons"], flush=True)
    if not result["passed"] and not (args.archive and result.get("terminal")):
        raise SystemExit(1 if result["eligible"] else 2)


if __name__ == "__main__":
    main()
