"""Check frozen routes from ten rendered openings against the original Boxoban squares."""

import argparse
from collections import deque
from functools import partial
import gzip
from hashlib import sha256
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import importlib.util
import json
from pathlib import Path
import sys
import tarfile
from tempfile import TemporaryDirectory
from threading import Thread

HERE = Path(__file__).resolve().parent
CASES = range(3, 13)
LEVELS = "272928a4e7c185fdf84daa523b298750b6ff08703cb0c20d3be7eff93acc5256"
TILES = {
    "#": "WALL",
    " ": "EMPTY",
    ".": "VOID",
    "$": "BLOCK",
    "@": "PLAYER",
    "*": "SUCCESS_BLOCK",
}
DELTAS = ((1, 0), (0, 1), (-1, 0), (0, -1))


def capture(levels):
    from playwright.sync_api import sync_playwright

    assert sha256(levels.read_bytes()).hexdigest() == LEVELS
    maps = levels.read_text().split("\n\n")
    directory = HERE / "openings"
    directory.mkdir(exist_ok=True)
    inputs = {}

    class Quiet(SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass

    with (
        TemporaryDirectory() as tmp,
        tarfile.open(HERE / "board-2-source.tar.gz") as archive,
    ):
        root = Path(tmp)
        for index in CASES:
            number, *lines = maps[index].splitlines()
            assert (
                number == f"; {index}"
                and len(lines) == 10
                and all(len(line) == 10 for line in lines)
            )
            case = root / str(index)
            archive.extractall(case, filter="data")
            js = case / "constants.js"
            header, old = js.read_text().split("export const levelOneMap = ", 1)
            grid = ",\n".join(
                "  [" + ", ".join(TILES[c] for c in row) + "]" for row in lines
            )
            js.write_text(header + "export const levelOneMap = [\n" + grid + "\n]\n")
            inputs[str(index)] = dict(
                rows=lines, constants_sha256=sha256(js.read_bytes()).hexdigest()
            )
        with (
            ThreadingHTTPServer(
                ("127.0.0.1", 0), partial(Quiet, directory=root)
            ) as http,
            sync_playwright() as pw,
        ):
            Thread(target=http.serve_forever, daemon=True).start()
            try:
                browser = pw.chromium.launch(channel="chrome")
                page = browser.new_page(
                    viewport={"width": 1050, "height": 880}, device_scale_factor=1
                )
                for index in CASES:
                    page.goto(
                        f"http://127.0.0.1:{http.server_port}/{index}/index.html",
                        wait_until="networkidle",
                    )
                    jpeg = page.screenshot(type="jpeg", quality=90)
                    (directory / f"{index:02d}.jpg").write_bytes(jpeg)
                    inputs[str(index)]["jpeg_sha256"] = sha256(jpeg).hexdigest()
                browser.close()
            finally:
                http.shutdown()
    (directory / "maps.json").write_text(json.dumps(inputs, indent=2) + "\n")


def load_module(name, file):
    spec = importlib.util.spec_from_file_location(name, file)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def distance(start, floor, boxes):
    seen = {start: 0}
    queue = deque([start])
    while queue:
        x, y = queue.popleft()
        for dx, dy in DELTAS:
            neighbor = x + dx, y + dy
            if neighbor in floor and neighbor not in boxes and neighbor not in seen:
                seen[neighbor] = seen[x, y] + 1
                queue.append(neighbor)
    return seen


def solve(module, jpeg, rows):
    board, _ = module.read_board(jpeg)
    if board is None:
        return {"status": "unreadable"}
    grid = {(x, y): c for y, row in enumerate(rows) for x, c in enumerate(row)}
    (player,) = [p for p, c in grid.items() if c == "@"]
    floor = {p for p, c in grid.items() if c != "#"}
    boxes = {p for p, c in grid.items() if c in "$*"}
    goals = {p for p, c in grid.items() if c in ".*"}

    def xy(cell):
        return cell % board.stride - 1, cell // board.stride - 1

    if (
        xy(board.player) != player
        or {xy(c) for c in board.boxes} != boxes
        or {xy(c) for c in board.goals} != goals
        or {xy(c) for c in board.floor} != set(distance(player, floor, set()))
    ):
        return {"status": "opening disagrees with reference map"}
    search = module.PushSearch(board)
    for calls in range(1, 201):
        route = search.advance()
        if route:
            break
        if not search.pending:
            return {"status": "search exhausted", "calls": calls}
    else:
        return {"status": "search budget", "calls": 200}
    walks = 0
    verified = []
    for cell, step in route:
        x, y = box = xy(cell)
        dx, dy = DELTAS[board.directions.index(step)]
        behind, dest = (x - dx, y - dy), (x + dx, y + dy)
        reachable = distance(player, floor, boxes)
        assert box in boxes and dest in floor - boxes and behind in reachable
        walks += reachable[behind]
        verified.append([x, y, dx, dy])
        boxes.remove(box)
        boxes.add(dest)
        player = box
    assert boxes == goals
    return dict(
        status="verified route",
        calls=calls,
        walks=walks,
        pushes=len(route),
        route=verified,
    )


def report():
    maps = json.loads((HERE / "openings/maps.json").read_bytes())
    assert set(maps) == set(map(str, CASES))
    levels = gzip.decompress((HERE / "openings/boxoban-test.txt.gz").read_bytes())
    assert sha256(levels).hexdigest() == LEVELS
    original = levels.decode().split("\n\n")
    ids = json.loads((HERE / "identity.json").read_bytes())
    old = HERE.parent / "crate_puzzle.py"
    assert sha256(old.read_bytes()).hexdigest() == ids["installed_module"]
    assert (
        sha256((HERE / "crate_puzzle.py").read_bytes()).hexdigest()
        == ids["trial_module"]
    )
    solvers = [
        load_module("warehouse_previous", old),
        load_module("warehouse_trial", HERE / "crate_puzzle.py"),
    ]
    out = {}
    for index in CASES:
        record = maps[str(index)]
        assert original[index].splitlines() == [f"; {index}", *record["rows"]]
        jpeg = (HERE / "openings" / f"{index:02d}.jpg").read_bytes()
        assert sha256(jpeg).hexdigest() == record["jpeg_sha256"]
        left, right = [solve(m, jpeg, record["rows"]) for m in solvers]
        saved = None
        if left["status"] == right["status"] == "verified route":
            assert left["pushes"] == right["pushes"]
            saved = left["walks"] - right["walks"]
        out[str(index)] = dict(installed=left, trial=right, walks_saved=saved)
    return out


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--capture", type=Path)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    if args.capture:
        capture(args.capture)
    result = report()
    if args.check:
        assert result == json.loads((HERE / "transfer.json").read_bytes())
    print(json.dumps(result, indent=2))
