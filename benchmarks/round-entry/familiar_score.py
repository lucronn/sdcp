"""Check historical SDK cameras, run the original picture referees and compare paired trajectories."""
from argparse import ArgumentParser
from collections import Counter
from contextlib import chdir
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import sys
import tarfile
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from PIL import Image


DRIVER = Path(__file__).with_name("familiar.py")
driver = run_path(str(DRIVER))
read, digest, save = (driver[name] for name in ("read", "digest", "save"))
FILES = ("practice.json", "gga_run_details.json", "submission.parquet", "turns.jsonl",
         "pictures.json", "camera-requests.jsonl")
SIDES = ("reference", "trial")
UNITS = dict(runner="obstacles cleared", drag="completed drops", aim="red targets hit",
             columns="settled player discs", discs="legal captures", field="safe squares uncovered")


def plan(lab, side, benchmarks):
    registration = read(lab / side / "settings.json")
    assert registration["recorder"] == digest(DRIVER)
    assert (registration["notebook"] == driver["REFERENCE"]) == (side == "reference")
    assert registration["cases"] == driver["settings"](benchmarks)
    return registration


def rows(folder):
    return [json.loads(line) for line in (folder / "turns.jsonl").read_bytes().splitlines()]


def pictures(folder):
    return [image for row in read(folder / "pictures.json") for _, image in row["recent"]]


def jumps(request, packet):
    """Read Space pulses from the accepted program, excluding the title key later."""
    if request["tool"] == "skip":
        return []
    tick = packet["frame"]
    if request["tool"] == "press_key":
        assert request["params"] == {"key": "Space"}
        moves = [(tick, tick + 2)]
    else:
        assert request["tool"] == "sequence"
        moves = []
        for step in request["params"]["steps"]:
            assert not step.get("buttons") and step.get("x") is None and step.get("y") is None
            end = tick + step["duration_frames"]
            if step["keys"]:
                assert step["keys"] == ["Space"] and end > tick
                moves.append((tick, end))
            tick = end
    actual = [(step["start_frame"], step["end_frame"]) for step in packet["program"]
              if step["keys"] == ["Space"]]
    assert actual == moves and len(actual) == 1
    return actual


def runner(folder, case, book, tools, reader):
    practice, official = tools["board"]["clock"](folder, case, book)
    camera = tools["camera"](folder, practice["steps"], tools["serialize"])
    stream, images, pulses = [], {}, []
    requests = sha256()
    for tick, (row, context, packet, _, _) in zip(range(4, 597, 4), camera, strict=True):
        info = packet["info"]
        assert tick == packet["frame"] and packet["elapsed_s"] == tick / 20
        assert info["fps"] == row["fps"] == 20 and info["grid_frames"] == row["grid_frames"] == 4
        assert [info["width"], info["height"]] == case["viewport"]
        assert info["remaining_s"] == round(30 - tick / 20, 1)
        assert not {"title", "genre", "game_id"}.intersection(info)
        assert all(info[k] == case[k] for k in ("controls", "description"))
        assert [t for t, _ in packet["frames"]] == [n / 20 for n in range(tick - 3, tick + 1)]
        assert packet["frames"][-1][1] == packet["image"] and row["image_bytes"] == len(packet["image"])
        assert 0 <= row["relay_ms"] < 200 and row["key"] == row["params"].get("key")
        assert tools["validate"](row["tool"], row["params"], *case["viewport"]) == row["params"]
        tools["receipt"](packet, stream[-1] if stream else None, "runner", tools["board"])
        if stream:
            pulses.extend(jumps(stream[-1], packet))
        assert not packet["held"]["buttons"]
        assert packet["held"]["keys"] == (["Space"] if any(a <= tick < b for a, b in pulses) else [])
        for t, data in packet["frames"]:
            images[round(t * 20)] = sha256(data).hexdigest()
        requests.update(bytes.fromhex(context["wire_sha256"]))
        stream.append(row)
    calls = Counter(r["tool"] for r in stream)
    assert calls["skip"] == official["cadence_stats"]["skipped"]
    assert not any(practice["missed_reply_clocks"].values())
    assert practice["frame_hashes"] == dict(frames=149, jpeg_bytes=sum(r["image_bytes"] for r in stream))
    card = dict(notebook=book, agent=practice["source_sha256"], seed=case["seed"], steps=len(stream),
                browser=official["render_stats"]["browser"], pictures=len(images), receipts=len(stream) - 1,
                first=images[1], calls=dict(calls), longest_ms=max(r["relay_ms"] for r in stream),
                evidence={key: digest(folder / key) for key in FILES}, ordered_requests=requests.hexdigest(),
                start=None, outcome=None)
    if not pulses:
        assert calls["skip"] == len(stream) and len(set(images.values())) == 1
        return card
    launch = pulses[0][0]
    assert stream[launch // 4 - 2]["tool"] == "press_key"
    first = next(i for i in images if images[i] != images[1])
    assert launch <= first <= launch + 1
    assert len(set(images[i] for i in range(first, first + 8))) >= 4

    def picture(frame):
        return Image.open(BytesIO((folder / "pictures" / (images[frame] + ".jpg")).read_bytes()))

    game = SimpleNamespace(images=images, picture=picture)
    result, _ = reader["pictured_outcome"](game, {}, reader["templates"](), reader["game_over_reader"]())
    # Each credited obstacle must be behind an airborne player after its own delivered jump.
    used = set()
    for event in result["clearances"]:
        eligible = [start for start, end in pulses[1:] if start not in used
                    and start <= event["airborne"] <= end + 10]
        assert eligible, ("Clearance without player jump", event)
        event["jump_frame"] = max(eligible)
        used.add(event["jump_frame"])
    result.update(first_play_frame=first, pulses=pulses)
    card.update(start=launch - 4, outcome=result)
    return card


def result(name, card, folder):
    stream, photos = rows(folder), pictures(folder)
    assert (card["steps"], card["pictures"], card["receipts"]) == (149, 596, 148)
    assert len(stream) == 149 and len(photos) == 596
    assert card["evidence"] == {key: digest(folder / key) for key in FILES}
    entry = point = None
    count = 0
    outcome = card["outcome"]
    if card["start"] is None:
        assert all(row["tool"] == "skip" for row in stream)
    else:
        if name == "runner":
            entry = outcome["first_play_frame"]
            count = len(outcome["clearances"])
            if count:
                point = outcome["clearances"][0]["behind"]
        elif name in ("drag", "aim"):
            assert outcome["opening"]["verified"]
            entry = outcome["opening"]["first_play_frame"]
            count = outcome["count"]
            if count:
                point = outcome["events"][0]["frame"]
        else:
            entry = outcome["first_board"]
            if name == "field":
                count = outcome["revealed"]
                if count:
                    point = outcome["first_reveal"]["frame"]
            else:
                moves = [event for event in outcome["history"] if "request" in event]
                count = len(moves)
                assert outcome["verified"] == count
                if moves:
                    point = moves[0]["frame"]
        ack = stream[card["start"] // 4]["previous"]
        assert ack["ok"] and ack["frame"] == card["start"] + 4 <= entry
        assert photos[entry - 1] != photos[0]
        if point:
            assert entry < point <= 596
    return dict(unit=UNITS[name], count=count, launch_request=card["start"], entry_frame=entry,
                entry_s=entry / 20 if entry else None, entry_image=photos[entry - 1] if entry else None,
                first_point_frame=point, first_point_s=point / 20 if point else None,
                first_point_image=photos[point - 1] if point else None)


def displaced_column_board(folder, benchmarks, images, error):
    """Accept only a one-frame vertical shift of the *previous* settled position."""
    frame = int(str(error).removeprefix("Unreadable position at "))
    assert 3 <= frame <= len(images) - 2
    source = benchmarks / "four-in-a-row"
    judge = read(source / "judge-cameras.json")["transfer"]
    pictured = run_path(str(source / "review.py"))["pictured"]
    shift = (judge["y"][1] - judge["y"][0]) // 2
    moved = dict(judge, y=[y + shift for y in judge["y"]])
    window = images[frame - 2:frame + 2]
    assert images.count(window[1]) == 1 and images[frame - 3] == window[0]
    before, raw, after, settled = [(folder / "pictures" / (key + ".jpg")).read_bytes() for key in window]
    assert pictured(BytesIO(raw), judge) is None
    last = pictured(BytesIO(before), judge)
    following = pictured(BytesIO(after), judge)
    assert last is not None and following is not None and last != following
    assert pictured(BytesIO(settled), judge) == following

    def translated(data):
        # The board's top and bottom edges must move together. Check all 42 cells
        # using the original color and radius rules at the translated centers.
        with Image.open(BytesIO(data)) as image:
            x = judge["x"][0] - 40
            top, bottom = judge["y"][0] - 32, judge["y"][-1] + 63
            if min(image.getpixel((x, top))) < 240 or image.getpixel((x, bottom))[0] > 30:
                return None
        return pictured(BytesIO(data), moved)

    assert translated(raw) == last
    # A damaged cell or a displaced board with a different state cannot pass.
    with Image.open(BytesIO(raw)) as image:
        for color in ("black", "red"):
            damaged = image.copy()
            x, y = moved["x"][0], moved["y"][-1]
            damaged.paste(color, (x - 14, y - 14, x + 15, y + 15))
            buffer = BytesIO()
            damaged.save(buffer, format="PNG")
            assert translated(buffer.getvalue()) != last
    report = dict(error=str(error), frame=frame, size=judge["size"], shift_y=shift, images=window,
                  unchanged_cells=len(last), following_position=following,
                  rejected=["unreadable cell", "unexpected player disc"])
    return raw, translated, report


def board_score(verify, folder, name, case, book, benchmarks, readers):
    try:
        return verify(folder, name, case, book, benchmarks, *readers)
    except ValueError as error:
        if name != "columns" or not str(error).startswith("Unreadable position at "):
            raise
        raw, translated, check = displaced_column_board(folder, benchmarks, pictures(folder), error)

    # Feed the independently checked board into the original legality and click
    # referee. Hashes, clocks, receipt checks and every other picture stay intact.
    referee = readers[0]["discs"]
    original = referee.positions

    def positions(directory, images, read_board, opening):
        def decode(data):
            return translated(data) if data == raw else read_board(data)
        return original(directory, images, decode, opening)

    referee.positions = positions
    try:
        card = verify(folder, name, case, book, benchmarks, *readers)
    finally:
        referee.positions = original
    card["shift_check"] = dict(check, seed=case["seed"], kit=case["kit"])
    return card


def grade(args):
    registration = plan(args.lab, args.side, args.benchmarks)
    book = registration["notebook"]
    sys.path[:0] = [str(args.kit), str(args.benchmarks / "dinosaur-runner")]
    pointers = run_path(str(args.benchmarks / "rewritten-controls/compare.py"))
    tools = pointers["readers"](args.benchmarks, args.kit)
    tools["receipt"] = pointers["verify_receipt"]
    boards = run_path(str(args.benchmarks / "rewritten-objectives/compare.py"))
    cameras = boards["readers"](args.benchmarks)
    reader = run_path(str(args.benchmarks / "dinosaur-runner/read_game.py"))
    scores = {}
    for label, case in registration["cases"].items():
        name = label.split("-")[0]
        folder = args.lab / args.side / label
        if name == "runner":
            card = runner(folder, case, book, tools, reader)
        elif name in ("drag", "aim"):
            card, _, _ = pointers["verify"](folder, name, case, book, {}, tools)
        else:
            card = board_score(boards["verify"], folder, name, case, book, args.benchmarks, cameras)
        card["progress"] = result(name, card, folder)
        scores[label] = card
        progress = card["progress"]
        print(args.side, label, progress["entry_s"], progress["first_point_s"], progress["count"],
              progress["unit"], flush=True)
    assert len({card["agent"] for card in scores.values()}) == 1
    save(args.lab / args.side / "scores.json", scores)


def replay(args):
    registration = plan(args.lab, args.side, args.benchmarks)
    assert digest(args.book) == registration["notebook"]
    review = run_path(str(args.benchmarks / "board-starts/replay.py"))
    for name, expected in review["READERS"].items():
        assert digest(args.benchmarks / name) == expected
    receipts = run_path(str(args.benchmarks / "notebook-receipts/replay.py"))
    camera = run_path(str(args.benchmarks / review["CAMERA"]))["camera_turns"]
    code = ["".join(c["source"]) for c in read(args.book)["cells"] if c["cell_type"] == "code"]
    with TemporaryDirectory() as folder, chdir(folder):
        stage = Path.cwd()
        files = receipts["restore"](args.book, args.benchmarks / review["CELLS"], stage)
        sys.path[:0] = [str(stage), str(args.kit)]
        helpers = run_path(str(args.benchmarks / "disc-captures/proof.py"))["compile_helpers"](code[-2])
        assert len(helpers) == 8
        games = {}
        for label, case in registration["cases"].items():
            game = review["replay"](args.lab / args.side / label, case, registration["notebook"],
                                    files["agent.py"], camera)
            games[label] = game
            print(args.side, label, game["matching_actions"], flush=True)
        loaded = receipts["loaded_files"](stage, files, args.kit)
    result = dict(notebook=registration["notebook"], loaded=sorted(loaded), games=games,
                  matches=sum(g["matching_actions"] for g in games.values()))
    assert result["matches"] == 1788
    save(args.lab / args.side / "replay.json", result)


def compare(args, *, write=True):
    plans = {side: plan(args.lab, side, args.benchmarks) for side in SIDES}
    scores = {side: read(args.lab / side / "scores.json") for side in SIDES}
    replayed = {side: read(args.lab / side / "replay.json") for side in SIDES}
    pairs = {}
    for label in driver["CASES"]:
        pair = {side: scores[side][label] for side in SIDES}
        for side, card in pair.items():
            folder = args.lab / side / label
            assert card["notebook"] == plans[side]["notebook"] == replayed[side]["notebook"]
            evidence = replayed[side]["games"][label]
            assert card["ordered_requests"] == evidence["ordered_requests"]
            assert all(card["evidence"][path] == pin for path, pin in evidence["evidence"].items())
            assert card["calls"] == evidence["controls"]
            assert (card["steps"], card["pictures"], card["receipts"]) == (
                evidence["matching_actions"], evidence["verified_pictures"], evidence["receipts"])
            assert card["progress"] == result(label.split("-")[0], card, folder)
        assert all(pair["reference"][k] == pair["trial"][k] for k in ("first", "seed", "browser"))
        a, b = (args.lab / side / label for side in SIDES)
        turns = zip(rows(a), rows(b), strict=True)
        divergence = next((x["frame"] for x, y in turns
                           if (x["tool"], x["params"]) != (y["tool"], y["params"])), None)
        cameras = zip(pictures(a), pictures(b), strict=True)
        prefix = next((i for i, (x, y) in enumerate(cameras) if x != y), 596)
        assert prefix >= (divergence or 596), (label, prefix, divergence)
        pairs[label] = dict(first_different_reply=divergence, matching_prefix=prefix,
                            **{side: card["progress"] for side, card in pair.items()})
        if write:
            print(label, *(pair[side]["progress"]["count"] for side in SIDES), flush=True)
    totals = {side: dict(entries=sum(p[side]["entry_frame"] is not None for p in pairs.values()),
                         scored=sum(p[side]["count"] > 0 for p in pairs.values())) for side in SIDES}
    all_runs = [card for group in scores.values() for card in group.values()]
    report = dict(results=pairs, totals=totals, longest_ms=max(r["longest_ms"] for r in all_runs),
                  steps=sum(r["steps"] for r in all_runs), receipts=sum(r["receipts"] for r in all_runs),
                  pictures=sum(r["pictures"] for r in all_runs))
    if write:
        save(args.lab / "comparison.json", report)
        print(totals)
    return report


def pack(args):
    privacy = run_path(str(args.benchmarks / "independent-circuit/archive.py"))["PRIVATE"]
    dest = args.lab / "cameras"
    dest.mkdir(exist_ok=True)
    for name in driver["FAMILIES"]:
        names = []
        for side in SIDES:
            scores = read(args.lab / side / "scores.json")
            for i in (1, 2):
                label = f"{name}-{i}"
                root = args.lab / side / label
                names.extend(root / file for file in FILES)
                assert scores[label]["evidence"] == {file: digest(root / file) for file in FILES}
                keys = set(pictures(root))
                for line in (root / "camera-requests.jsonl").read_bytes().splitlines():
                    keys.update(k for _, k in json.loads(line)["history"])
                assert all(len(k) == 64 and bytes.fromhex(k).hex() == k for k in keys)
                names.extend(root / "pictures" / (key + ".jpg") for key in keys)
        path = dest / (name + ".tar.xz")
        names.sort(key=lambda p: (p.name, p))
        with tarfile.open(path, "x:xz", preset=3) as archive:
            for item in names:
                assert item.resolve() == item
                data = item.read_bytes()
                assert not privacy.search(data), item
                if item.suffix == ".jpg":
                    assert sha256(data).hexdigest() == item.stem
                header = tarfile.TarInfo(str(item.relative_to(args.lab)))
                header.size = len(data)
                archive.addfile(header, BytesIO(data))
        with tarfile.open(path) as archive:
            for member, item in zip(archive, names, strict=True):
                assert member.name == str(item.relative_to(args.lab))
                assert archive.extractfile(member).read() == item.read_bytes()
        print(name, path.stat().st_size, digest(path), flush=True)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=("grade", "replay", "compare", "pack"))
    for arg in ("benchmarks", "kit", "lab"):
        cli.add_argument(arg, type=lambda x: Path(x).resolve())
    cli.add_argument("side", nargs="?", choices=SIDES)
    cli.add_argument("book", nargs="?", type=lambda x: Path(x).resolve())
    options = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    if options.mode == "replay" and options.book is None:
        cli.error("Replay needs the original notebook")
    if options.mode in {"grade", "replay"} and options.side is None:
        cli.error("Select reference or trial")
    dict(grade=grade, replay=replay, compare=compare, pack=pack)[options.mode](options)
