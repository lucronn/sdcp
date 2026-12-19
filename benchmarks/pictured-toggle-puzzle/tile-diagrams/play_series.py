"""Open each registered game in a temporary window and retain the original SDCP crops."""

import asyncio
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import time

import numpy as np
from PIL import Image

from desktop.form_runtime import form_runtime_client
from desktop.game_runtime import NativeSampler
from desktop.input_client import InputClient


def write(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n")


async def locate(view, previous, directory, reader):
    # The smaller rectangle is the last measured upstream board. If the new
    # window moved, find its actual border inside the larger bounded crop.
    boxes = ([402, 287, 248, 248], [398, 283, 256, 256])
    stop = time.monotonic() + 55
    while time.monotonic() < stop:
        for box in boxes:
            try:
                snap = await view.capture(box)
            except (TimeoutError, RuntimeError, ValueError):
                continue
            if str(snap.surface) == previous:
                continue
            image = Image.frombytes("RGBA", snap.physical[2:], snap.rgba).convert("RGB")
            if image.size != tuple(box[2:]):
                continue
            layout = reader(np.asarray(image.convert("L"), dtype=np.int16))
            if layout is None:
                continue
            xs, ys = layout[:2]
            if (
                len(xs) != 6
                or len(ys) != 6
                or (xs[-1] - xs[0], ys[-1] - ys[0]) != (240, 240)
            ):
                continue
            left, top = (
                box[0] + round((xs[0] + xs[-1]) / 2) - 124,
                box[1] + round((ys[0] + ys[-1]) / 2) - 124,
            )
            viewport = {
                "board": [left, top, 248, 248],
                "status": [box[0] + xs[0] - 24, box[1] + ys[-1] + 19, 250, 39],
                "columns": 5,
                "rows": 5,
            }
            write(directory / "viewport.json", viewport)
            image.save(directory / "opening-crop.png")
            write(
                directory / "opening-crop.json",
                {
                    "bounds": box,
                    "surface": str(snap.surface),
                    "frame": int(snap.frame),
                    "ns": int(snap.timestamp),
                },
            )
            return str(snap.surface), viewport
        await asyncio.sleep(0.4)
    raise RuntimeError("The new window did not present a measured five-by-five board")


async def run(root, previous_tools, official, recovery=None):
    # Do not start a new board until the preceding one has released its input lease.
    sys.path.insert(0, str(previous_tools))
    from game_window import open_game, close_game

    sys.path.insert(0, str(root / "candidate-runtime"))
    from tile_toggle import _read_layout

    protocol = json.loads((root / "protocol.json").read_bytes())
    identity = json.loads((root / "identity.json").read_bytes())
    schedule = json.loads(recovery.read_bytes()) if recovery else protocol
    assert schedule["candidate"] == identity["candidate"]
    runtime = {
        "candidate": root / "candidate-runtime",
        "parent": previous_tools / "split-runtime",
    }
    for role, folder in runtime.items():
        expected = identity["module" if role == "candidate" else "previous_module"]
        assert sha256((folder / "tile_toggle.py").read_bytes()).hexdigest() == expected
        assert (
            sha256((folder / "agent.py").read_bytes()).hexdigest()
            == identity[role + "_agent"]
        )
    output = root / "external"
    output.mkdir(exist_ok=True)
    async with form_runtime_client() as bridge:
        view = NativeSampler(bridge)
        for tag, board, role in schedule["games"]:
            directory = output / tag
            if (directory / "job.json").exists():
                old = json.loads((directory / "job.json").read_bytes())
                assert (
                    isinstance(old["exit"], int)
                    and old["board"] == board
                    and old["role"] == role
                )
                continue
            if directory.exists():
                raise RuntimeError(
                    f"An incomplete original attempt exists in {directory}"
                )
            client = await InputClient().connect()
            try:
                assert not (await client.status())["leased"]
            finally:
                await client.close()
            old = await view.capture([402, 287, 248, 248])
            prior = str(old.surface)
            print(tag, role, "starting", flush=True)
            start = time.monotonic_ns()
            open_game(directory, board)
            job = {
                "board": board,
                "role": role,
                "notebook": identity[role],
                "previous_surface": prior,
                "start_ns": start,
            }
            try:
                surface, viewport = await locate(view, prior, directory, _read_layout)
                job["surface"] = surface
                args = [
                    sys.executable,
                    str(root / "play_guest.py"),
                    "--runtime",
                    str(runtime[role]),
                    "--official",
                    str(official),
                    "--protocol",
                    str(root / "protocol.json"),
                    "--out",
                    str(directory / "take1"),
                    "--board",
                    *map(str, viewport["board"]),
                    "--status",
                    *map(str, viewport["status"]),
                    "--surface",
                    surface,
                    "--click-limit",
                    "50",
                ]
                with (directory / "controller.log").open("x") as log:
                    job["exit"] = subprocess.run(
                        args, stdout=log, stderr=subprocess.STDOUT, check=False
                    ).returncode
            except BaseException as error:
                job["error"] = str(error)
                job["exit"] = 1
                raise
            finally:
                close_game(directory)
                job["end_ns"] = time.monotonic_ns()
                write(directory / "job.json", job)
            if job["exit"]:
                raise RuntimeError(f"Controller failed in {tag}")
            print(
                tag, (directory / "take1/result.json").read_text().strip(), flush=True
            )
            await asyncio.sleep(0.8)


if __name__ == "__main__":
    asyncio.run(run(*(Path(s).resolve() for s in sys.argv[1:])))
