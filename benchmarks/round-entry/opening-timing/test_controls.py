"""Check steering through the first quiet retry on recorded one-button requests."""
from argparse import ArgumentParser
from collections import deque
from contextlib import closing
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import sys


# Written equivalent, first gameplay press (frame, ms), recorded quiet retry.
CASES = {
    "rolls": ("Tap Space to change angle. Hold Space to fire.", (12, 400), 284),
    "twhols": ("Press Space to turn.", (24, 100), 332),
    "notturn": ("Hold Space to turn & speed up.", (12, 100), 456),
}
GOAL = "Get the highest score you can."
OFFER = GOAL + " You can play again after game over."
RETRY = "Press Space to start or retry after game over."
START = "Press Space to start."
JUMP = "Press Space to jump into the first round."


def dim_title(records, reply):
    """At the first steering decision, dim the background while retaining the title marks."""
    from agent import Agent
    from PIL import Image

    packet, tools, _ = records[2]
    title = records[0][0]["image"]
    assert packet["frame"] == 12 and packet["frames"][0][1] == title
    frames = packet["frames"][:1]
    with Image.open(BytesIO(title)) as source:
        gray = source.convert("L")
        for (time, _), cap in zip(packet["frames"][1:], (190, 170, 150), strict=True):
            stream = BytesIO()
            gray.point(lambda value: min(value, cap)).save(stream, format="JPEG", quality=95)
            frames.append((time, stream.getvalue()))
    edited = dict(packet, image=frames[-1][1], frames=frames)
    controls = packet["info"]["controls"]
    results = {}
    for label, text in (("retry", controls), ("first", controls.replace(RETRY, START))):
        player = Agent()
        for original, catalog, expected in records[:2]:
            assert reply(player, original, catalog, text, OFFER) == expected
        results[label] = reply(player, edited, tools, text, OFFER)
    assert results == {"retry": 400, "first": 0}, results
    return dict(edited_frame=12, replies_ms=results)


def check_game(game, records, reply):
    from agent import Agent

    written, first, stop = CASES[game]
    canonical = records[0][0]["info"]["controls"]
    assert canonical.startswith("Space is the only button. " + RETRY + "\n")
    assert len(records) * 4 == stop and records[-1][2] == 100
    presses = [(packet["frame"], ms) for packet, _, ms in records[:-1] if ms]
    assert presses[:2] == [(4, 100), first], game
    # The same non-opening picture persisted for a full second with Space released at the retry.
    still = deque((image for packet, _, _ in records for _, image in packet["frames"]), maxlen=21)
    last = records[-1][0]
    assert len(still) == 21 and len(set(still)) == 1 and still[-1] != records[0][0]["image"]
    assert not last["held"]["keys"] and not last["program_left_s"]

    trials = {}
    for form, original in (("labelled", canonical), ("written", RETRY + " " + written)):
        for objective, goal in (("offer", OFFER), ("score_only", GOAL)):
            for label, heading in (("retry", RETRY), ("first", START), ("jump_into", JUMP)):
                player = Agent()
                text = original.replace(RETRY, heading)
                name = f"{form}/{objective}/{label}"
                for packet, tools, expected in records:
                    ms = reply(player, packet, tools, text, goal)
                    if packet["frame"] == stop and heading != RETRY:
                        expected = 0
                    assert ms == expected, (game, name, packet["frame"], expected, ms)
                trials[name] = ms
    return dict(first_gameplay=first, presses_before_stop=len(presses), matched_before_stop=len(records) - 1,
                stop_frame=stop, stop_seconds=stop / 20, stop_replies_ms=trials)


def check(args):
    rounds = args.benchmarks / "round-entry"
    study = run_path(str(rounds / "round-instructions/compare.py"))
    replay = run_path(str(rounds / "still-questions/replay.py"))
    library = replay["library"]
    library["opening"]["installed"](args)
    source = rounds / "restart-phrases/transfer"
    summary = replay["pinned"](source / "summary.json", study["SUMMARY"])

    def reply(player, packet, tools, text, goal):
        info = dict(packet["info"], controls=text, description=goal)
        return study["physical"](*replay["play"](player, dict(packet, info=info), tools))

    games = {}
    for game, (_, _, stop) in CASES.items():
        folder = source / "games" / game
        card = replay["pinned"](folder / "result.json", summary["games"][game]["result"])
        assert card["game"] == game and card["registration"] == study["REGISTRATION"]
        archive = folder / "pictures.tar.xz"
        assert replay["digest"](archive) == card["archive"]["sha256"]
        recorded = card["players"]["usual"]
        records, wires = [], sha256()
        with study["recordings"](args.benchmarks, archive, card) as cameras:
            library["opening"]["panel"]["verify_files"](cameras["usual"], recorded["evidence"])
            with closing(library["requests"](args, cameras["usual"], recorded)) as turns:
                for row, context, packet, tools, _ in turns:
                    assert packet["frame"] == 4 * (len(records) + 1) and not packet["history"]
                    info = packet["info"]
                    assert info["description"] == OFFER and not {"game", "title", "game_id", "genre"}.intersection(info)
                    assert not records or info["controls"] == records[0][0]["info"]["controls"]
                    wires.update(bytes.fromhex(context["wire_sha256"]))
                    records.append((packet, tools, study["physical"](row["tool"], row["params"])))
                    if packet["frame"] == stop:
                        break
        games[game] = dict(original_requests=wires.hexdigest(), **check_game(game, records, reply))
        if game == "rolls":
            dimmed = dim_title(records, reply)
    return dict(notebook=args.pin, source=study["SUMMARY"], games=games, edited_title=dimmed)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("benchmarks", "kit", "build"):
        cli.add_argument(field, type=lambda path: Path(path).resolve())
    cli.add_argument("pin")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    print(json.dumps(check(cli.parse_args()), indent=2, allow_nan=False))
