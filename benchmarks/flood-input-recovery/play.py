"""Run the two registered boards through the organizer relay and retain every decision picture."""

import argparse
import asyncio
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import tarfile
import zipfile

HERE = Path(__file__).resolve().parent
BOARDS = ((8, 768, 643309, "refusal"), (10, 872, 643327, "substitution"))


def prepare(kit, archive):
    kit.mkdir()
    with zipfile.ZipFile(archive) as z:
        for name in z.namelist():
            if (
                name.startswith(("gga/", "kaggle_evaluation/")) or name == "games.json"
            ) and not name.endswith("/"):
                target = (kit / name).resolve()
                assert target.is_relative_to(kit)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(z.read(name))
    dest = kit / "assets/external-flood"
    dest.mkdir(parents=True)
    with tarfile.open(HERE / "upstream.tar.xz") as tape:
        for name in ("flood.html", "flood.js", "flood.wasm", "licence.html"):
            (dest / name).write_bytes(tape.extractfile("upstream/" + name).read())
    return {
        str(f.relative_to(kit)): sha256(f.read_bytes()).hexdigest()
        for f in sorted(dest.iterdir())
    }


def write(path, record):
    path.write_text(json.dumps(record, indent=2) + "\n")


def save_picture(output, jpeg):
    key = sha256(jpeg).hexdigest()
    file = output / "pictures" / (key + ".jpg")
    if not file.exists():
        file.write_bytes(jpeg)
    return key


async def game(output, case, role, book, side, width, seed, mode, player):
    from browser_trial import Seeded, observe
    from gga.protocol import notice
    from referee import Referee

    folder = output / case
    folder.mkdir()
    browser = Seeded(f"{side}x{side}c6m2", seed, width)
    meta = dict(
        role=role,
        notebook=sha256(book.read_bytes()).hexdigest(),
        side=side,
        width=width,
        seed=seed,
        mode=mode,
    )
    write(folder / "case.json", meta)
    try:
        await browser.start()
        await browser.inputs.advance(12)
        ack = {}
        opening = await browser._capture()
        ref = Referee(opening, side, width)
        write(
            folder / "opening.json",
            dict(
                image=save_picture(output, opening),
                viewport=list(browser.viewport),
                box=[ref.x, ref.y, ref.x + 32 * side, ref.y + 32 * side],
            ),
        )
        asks, accepted, uniform, waiting = 0, 0, 0, 0
        interrupted = False
        last = opening
        stop = "turn limit"
        with (folder / "turns.jsonl").open("x", buffering=1) as out:
            for index in range(80):
                jpeg = opening if index == 0 else await browser._capture()
                last = jpeg
                board = ref.board(jpeg)
                observation = observe(browser, jpeg, ack)
                response, ms = player(observation)
                tool, params = response["tool"], response["params"]
                assert tool in ("click", "skip"), response
                if tool == "click":
                    asks += 1
                interrupt = (
                    mode != "clean"
                    and not interrupted
                    and tool == "click"
                    and asks == 3
                )
                actual_tool, actual_params = tool, dict(params)
                skipped_notice = None
                if interrupt:
                    interrupted = True
                    if mode == "refusal":
                        actual_params["x"] = -1
                    elif mode == "substitution":
                        actual_tool, actual_params = "skip", {}
                        skipped_notice = notice("unusable_reply")
                verdict = await browser.inputs.start_at_point(
                    actual_tool, actual_params
                )
                frame = observation.frame
                await browser.inputs.advance(4, hold_last=True)
                following = dict(
                    tool=actual_tool,
                    ok=verdict.get("ok", True),
                    error=verdict.get("error"),
                    frame=browser.episode_frame,
                )
                if skipped_notice:
                    following["notice"] = skipped_notice
                if "replaced" in verdict:
                    following["replaced"] = verdict["replaced"]
                if interrupt and mode == "refusal":
                    assert following["ok"] is False and "outside" in following["error"]
                elif not following["ok"]:
                    raise ValueError(f"Unexpected refusal: {verdict}")
                if actual_tool == "click" and following["ok"]:
                    accepted += 1
                if interrupted and tool == "skip" and not interrupt:
                    waiting += 1
                elif tool == "click" and not interrupt:
                    waiting = 0
                uniform = (
                    uniform + 1
                    if board and len(set(board)) == 1 and tool == "skip"
                    else 0
                )
                record = dict(
                    frame=frame,
                    seconds=observation.elapsed_s,
                    image=save_picture(output, jpeg),
                    prior=ack,
                    tool=tool,
                    params=params,
                    delivered_tool=actual_tool,
                    delivered_params=actual_params,
                    verdict=verdict,
                    next_receipt=following,
                    controlled_fault=interrupt,
                    relay_ms=ms,
                )
                out.write(json.dumps(record, separators=(",", ":")) + "\n")
                ack = following
                if uniform >= 7:
                    stop = "uniform board and seven waits"
                    break
                if (
                    role == "parent"
                    and mode != "clean"
                    and interrupted
                    and waiting >= 10
                    and not uniform
                ):
                    stop = "ten waits after the withheld click"
                    break
        last = await browser._capture()
        write(
            folder / "end.json",
            dict(
                stop=stop,
                requested_clicks=asks,
                accepted_clicks=accepted,
                final=save_picture(output, last),
                final_frame=browser.episode_frame,
            ),
        )
    finally:
        await browser.close()


async def series(args):
    output = args.output.resolve()
    output.mkdir()
    (output / "pictures").mkdir()
    kit = output / "kit"
    assets = prepare(kit, args.official)
    write(
        output / "kit.json",
        dict(
            archive_sha256=sha256(args.official.read_bytes()).hexdigest(),
            assets=assets,
            protocol_sha256=sha256((kit / "gga/protocol.py").read_bytes()).hexdigest(),
        ),
    )
    os.environ.update(GGA_ROOT=str(kit), GGA_HEADLESS="1")
    sys.path[:0] = [str(kit), str(args.practice_runner.parent.resolve())]
    from contest_server import server
    from build_trial import PARENT

    books = {"parent": PARENT, "candidate": args.candidate.resolve()}
    with (
        server(books["parent"], output / "parent-server") as parent,
        server(books["candidate"], output / "candidate-server") as trial,
    ):
        for side, width, seed, fault in BOARDS:
            for mode in ("clean", fault):
                for role, player in (("parent", parent), ("candidate", trial)):
                    name = f"{seed}-{role}-{mode}"
                    await game(
                        output, name, role, books[role], side, width, seed, mode, player
                    )
                    print(
                        name,
                        (output / name / "end.json")
                        .read_text()
                        .strip()
                        .replace("\n", " "),
                        flush=True,
                    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("official", "practice_runner", "candidate", "output"):
        parser.add_argument(arg, type=Path)
    asyncio.run(series(parser.parse_args()))
