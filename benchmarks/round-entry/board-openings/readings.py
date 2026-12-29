"""Recover the exact opening frames and delivered moves shown in the side-by-side replay."""
from argparse import ArgumentParser
from contextlib import contextmanager
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from compare import BASE, CANDIDATE, digest, fields, read, recordings, tour


PAIRS = {"columns": "followup", "field": "crossed"}


@contextmanager
def cameras(benchmarks, results, game):
    study = benchmarks / "round-entry"
    group = PAIRS[game]
    source = study / group / "rematch"
    register = study / "tour/registration.json"
    assert digest(register) == tour.REGISTRATION
    for name, pin in read(register)["sets"][group]["files"].items():
        assert digest(source / name) == pin
    directory = results / "games" / group / game
    row = read(directory / "result.json")
    assert (row["group"], row["game"]) == (group, game)
    assert (row["baseline"], row["candidate"]) == (BASE, CANDIDATE)
    original = study / "tour/games" / group / game
    assert row["source"] == digest(original / "result.json")
    previous = read(original / "result.json")
    assert previous["registration"] == row["registration"] == tour.REGISTRATION
    camera = row["attempts"]["r26"][0]["camera"]
    assert camera == previous["players"]["r24"]["camera"]
    with TemporaryDirectory() as tmp:
        work = Path(tmp).resolve()
        stage = run_path(str(study / "independent/prepare.py"))["runner"]
        stage(benchmarks, study / "contrast-checks/build.json", work / "engine")
        schema = run_path(str(work / "engine/archive.py"))
        cards = run_path(str(study / "rematches/cameras.py"))["cards"](source, game)
        known = recordings.recorded(schema, source, game, cards, work)
        if camera in cards:
            old = work / "pairs" / (game + "-" + camera)
        else:
            old = work / camera
            pin = previous["added"][camera]
            archive = original / (camera + ".tar.xz")
            assert digest(archive) == pin["sha256"]
            recordings.restore(schema, archive, known, old)
            assert all(digest(old / p) == value for p, value in pin["evidence"].items())
        fields.include_pictures(known, old)
        archive = directory / "r27.tar.xz"
        assert digest(archive) == row["added"]["sha256"]
        new = work / "r27"
        recordings.restore(schema, archive, known, new)
        assert all(digest(new / p) == value for p, value in row["players"]["r27"]["evidence"].items())
        yield {"r26": ledger(old), "r27": ledger(new)}, row


def ledger(folder):
    pictures = {}
    for record in read(folder / "pictures.json"):
        for timestamp, key in record["recent"]:
            pictures[round(20 * timestamp)] = key
    assert sorted(pictures) == list(range(1, 597))
    turns = {t["frame"]: t for t in map(json.loads, (folder / "turns.jsonl").read_bytes().splitlines())}
    assert sorted(turns) == list(range(4, 597, 4))
    assert all(turn["image_sha256"] == pictures[t] for t, turn in turns.items())
    return folder / "pictures", pictures, turns


def delivered(turns, tick):
    turn = turns[tick]
    reply = turns[tick + 4]["previous"]
    assert reply["tool"] == turn["tool"] and reply["ok"] and not reply.get("refused")
    assert reply["frame"] == tick + 4 and tick < reply["run_frame"] <= tick + 4
    return dict(request=tick, applied=reply["run_frame"], receipt=reply["frame"],
                action=[turn["tool"], turn["params"]], relay_ms=turn["relay_ms"])


def column_evidence(player, obs):
    import numpy as np
    from agent import game_thumbnail
    from column_game import cell_colors, stationary

    state = player.unfamiliar.columns
    picture = game_thumbnail(obs.image, 600)
    colors = cell_colors(picture, state.grid)
    filled = np.max(abs(colors - state.empty), axis=1) > 38
    known = state.confirmed[0] | state.confirmed[1]
    missing = []
    for index, visible in enumerate(filled):
        column, level = divmod(index, 6)
        if not visible and known & (1 << (column * 7 + level)):
            missing.append([column, level])
    return dict(frame=obs.frame, stationary=stationary(obs), filled=int(filled.sum()),
                confirmed=known.bit_count(), missing=missing, finish=state.finished)


def corner_evidence(player, obs):
    import numpy as np
    from agent import slide_number
    from minefield import read_tile
    from probe import picture

    state = player.unfamiliar.minefield
    grid = state.grid
    rgb = picture(obs.image)
    gray = np.asarray(rgb.convert("L"), dtype=np.int16)
    tile = next(iter(grid.tiles(gray)))
    height, width = tile.shape
    cx, cy = slice(width//4, 3*width//4), slice(height//4, 3*height//4)
    edges = (tile[0, cx], tile[-1, cx], tile[cy, 0], tile[cy, -1])
    inside = np.median(tile[height//5:4*height//5, width//5:4*width//5])
    x, y = grid.xs[0], grid.ys[0]
    divisor = 6 if grid.separated else 10
    dx, dy = max(2, width//divisor), max(2, height//divisor)
    face = rgb.crop((x+dx, y+dy, x+width-dx, y+height-dy))
    return dict(frame=obs.frame, border_contrast=[float(inside-np.median(edge)) for edge in edges],
                isolated_digit=slide_number(face, 3), pending=state.pending,
                tile=read_tile(tile, rgb, x, y, slide_number, grid.separated),
                accepted_board=state.board is not None)


def explain(benchmarks, game, folder):
    """Replay the emitted requests and inspect what stayed unresolved after scoring."""
    from functools import partial
    from agent import Agent
    from gga.protocol import Observation, ToolSpec
    from kaggle_evaluation.core.relay import Client
    from probe import take_step

    camera = run_path(str(benchmarks / "unfamiliar-paddle/camera_replay.py"))["camera_turns"]
    player = Agent()
    samples = []
    for turn, _, packet, tools, _ in camera(folder, 149, partial(Client.serialize_request, None)):
        obs = Observation(**packet)
        action = take_step(player, (obs, [ToolSpec(**t) for t in tools], None))
        assert action == [turn["tool"], turn["params"]]
        if game == "columns" and obs.frame in (120, 136, 164, 596):
            samples.append(column_evidence(player, obs))
        if game == "field" and obs.frame in (24, 596):
            samples.append(corner_evidence(player, obs))
    assert obs.frame == 596
    return samples


def extract(benchmarks, results, save):
    before, after = (read(results / name) for name in ("previous.json", "current.json"))
    report = {}
    if save:
        save.mkdir(parents=True, exist_ok=True)
    for game in PAIRS:
        with cameras(benchmarks, results, game) as (streams, row):
            opening = 12 if game == "columns" else 16
            player = row["players"]["r27"]
            assert before[game]["images"] == after[game]["images"]
            assert row["players"]["r26"]["score"] == 0 and player["score"] >= 1
            _, old, prior = streams["r26"]
            _, new, turns = streams["r27"]
            prefix = row["pictures"]["common_pictures"]
            assert all(old[t] == new[t] for t in range(1, prefix + 1))
            assert all(prior[t]["tool"] == "skip" for t in range(prefix, 597, 4))
            observed = [key for strip in after[game]["images"] for key in strip]
            assert observed[:opening] == [new[t] for t in range(1, opening + 1)]
            start = delivered(turns, 4)
            assert start["action"] == ["press_key", {"key": "Enter"}]
            assert start["request"] == player["launch_request"] and start["receipt"] == player["launch_receipt"]
            points = []
            for event in player["events"]:
                click = delivered(turns, event["request"])
                assert click["receipt"] == event["receipt"]
                assert click["action"] == ["click", event["params"]]
                points.append(dict(**click, visible=event["frame"]))
            assert points[0]["request"] == opening
            photos = {}
            samples = [("earlier", "r26", 596), ("opening", "r27", opening),
                       ("point", "r27", points[0]["visible"]), ("end", "r27", 596)]
            if len(points) > 1:
                samples.append(("last", "r27", points[-1]["visible"]))
            for label, role, tick in samples:
                directory, pictures, _ = streams[role]
                pin = pictures[tick]
                original = directory / (pin + ".jpg")
                assert digest(original) == pin
                name = game + "-" + label + ".jpg"
                photos[name] = dict(player=role, frame=tick, sha256=pin)
                if save:
                    target = save / name
                    if not target.exists():
                        with target.open("xb") as output:
                            output.write(original.read_bytes())
                    assert digest(target) == pin
            samples = explain(benchmarks, game, streams["r27"][0].parent)
            report[game] = dict(start=start, points=points, photos=photos, samples=samples)
    return report


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("benchmarks", "results", "modules", "kit"):
        cli.add_argument(key, type=lambda path: Path(path).resolve())
    cli.add_argument("--save", type=Path)
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    args = cli.parse_args()
    sys.path[:0] = [str(args.modules), str(args.kit)]
    build = read(args.results / "build.json")
    assert build["notebook"] == CANDIDATE
    assert all(digest(args.modules / name) == pin for name, pin in build["files"].items())
    print(json.dumps(extract(args.benchmarks, args.results, args.save), indent=2, allow_nan=False))
