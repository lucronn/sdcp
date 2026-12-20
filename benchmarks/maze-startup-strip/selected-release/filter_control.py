"""Isolate the released board filter from routing decisions on the same recorded pictures."""
import argparse
import gzip
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import replay

MODES = ("fallback", "incremental")


def worker(mode, capture, runtime, official, catalog):
    sys.path[:0] = [str(runtime), str(official)]
    import agent
    import jpeg_rows

    if mode == "fallback":
        # Exercise the release's existing fallback without changing JPEG decoding or routing.
        jpeg_rows.MazeBoardFilter.create = classmethod(lambda cls: None)

    calls = []
    if capture:
        normalize = agent.DungeonReadings.normalize
        step = agent.Agent.step

        def observe_step(entrant, obs, tools):
            calls.append({"frame": obs.frame, "image": sha256(obs.image).hexdigest(), "boards": []})
            return step(entrant, obs, tools)

        def observe_board(readings, *args, **kwargs):
            board = normalize(readings, *args, **kwargs)
            assert (board.mode, board.size) == ("RGB", (720, 480))
            calls[-1]["boards"].append({"rgb": sha256(board.tobytes()).hexdigest(),
                                       "incremental": readings.maze_filter is not None})
            return board

        agent.Agent.step = observe_step
        agent.DungeonReadings.normalize = observe_board

    rows = replay.worker("candidate", runtime, official, catalog, HERE / "identity.json")
    if not capture:
        return rows
    ordered = iter(calls)
    by_game = {}
    for game, turns in rows.items():
        by_game[game] = [next(ordered) for _ in turns]
        assert all((c["image"], c["frame"]) == (r["image_sha256"], r["frame"])
                   for c, r in zip(by_game[game], turns))
    assert next(ordered, None) is None
    return by_game


def measure(host, runtime, official, catalog, output):
    def fresh(mode, capture):
        cmd = [sys.executable, "-B", __file__, "worker", mode, "boards" if capture else "clocks",
               str(runtime), str(official), str(catalog)]
        return json.loads(subprocess.check_output(cmd))

    boards = {mode: fresh(mode, True) for mode in MODES}
    pairs = []
    for index in range(5):
        order = MODES if index % 2 == 0 else tuple(reversed(MODES))
        pairs.append({mode: fresh(mode, False) for mode in order})
    data = {"host": host, "notebook": json.loads((runtime / "listening.json").read_bytes())["notebook_sha256"],
            "native_jpeg_sha256": sha256((runtime / "jpeg_rows_v1.so").read_bytes()).hexdigest(),
            "boards": boards, "pairs": pairs}
    output.write_bytes(gzip.compress(json.dumps(data, separators=(",", ":")).encode(), mtime=0))


def report(host):
    from opening_cost import ROLES, costs, identities, load
    from PIL import Image
    frozen = identities()
    release = load(HERE / f"{host}-pairs.json.gz")
    data = load(HERE / f"{host}-filter.json.gz")
    assert data["host"] == host and data["notebook"] == release["notebooks"]["candidate"] == frozen["candidate"]
    assert data["native_jpeg_sha256"] == release["native_jpeg_sha256"]["candidate"]
    assert len(data["pairs"]) == 5
    games, pictures = replay.load_tape()
    result = {}
    for game, tape in games.items():
        rows = tape["turns"]
        originals = [(r["frame"], r["image_sha256"]) for r in rows]
        assert all(jpeg in pictures for _, jpeg in originals)
        traces = {mode: data["boards"][mode][game] for mode in MODES}
        assert all([(r["frame"], r["image"]) for r in trace] == originals for trace in traces.values())
        scene_reads = [r["scene_measured"] for r in release["pairs"][0]["candidate"][game]]
        assert all([len(r["boards"]) for r in trace] == [int(read) for read in scene_reads]
                   for trace in traces.values())
        board_count = 0
        for left, right in zip(traces["fallback"], traces["incremental"]):
            reference, actual = left["boards"], right["boards"]
            assert [r["rgb"] for r in reference] == [r["rgb"] for r in actual]
            assert all(len(bytes.fromhex(r["rgb"])) == 32 for r in actual)
            assert all(r["incremental"] is False for r in reference)
            assert all(r["incremental"] is True for r in actual)
            if actual:
                with Image.open(BytesIO(pictures[right["image"]])) as jpeg:
                    assert jpeg.size == (1600, 1000)
                    width, height = jpeg.size
                    tile = min(width / 30, height / 22)
                    x, y = (width - 30 * tile) / 2, (height - 20 * tile) / 2
                    whole = jpeg.convert("RGB").resize((720, 480), Image.Resampling.BILINEAR,
                                                       box=(x, y, x + 30 * tile, y + 20 * tile))
                assert [r["rgb"] for r in actual] == [sha256(whole.tobytes()).hexdigest()], (
                    host, game, right["frame"], "normalized board differs from full resize")
            board_count += len(actual)
        assert board_count > 0
        samples = []
        for index, pair in enumerate(data["pairs"]):
            assert list(pair) == list(MODES if index % 2 == 0 else reversed(MODES))
            for mode in MODES:
                measured = pair[mode][game]
                assert len(measured) == len(rows)
                assert [r["scene_measured"] for r in measured] == scene_reads
                for r, orig in zip(measured, rows):
                    assert all(r[k] == orig[k] for k in ("frame", "image_sha256", "tool", "params"))
                    assert r["cpu"] > 0 and r["wall"] > 0
            samples.append({role: pair[mode][game] for role, mode in zip(ROLES, MODES)})
        frames = {f for f, _ in originals if f <= 64}
        times = costs(samples, frames)
        result[game] = {"identical_rgb_boards": board_count, "matched_controls_per_worker": len(rows),
                        "through_frame": max(frames), "fallback_cpu_ms": times["previous_ms"],
                        "incremental_cpu_ms": times["selected_ms"], "cpu_reduction_pct": times["reduction_pct"],
                        "faster_pairs": times["faster_pairs"]}
    return {"host": host, "notebook": frozen["candidate"], "alternating_pairs": 5, "games": result}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    work = commands.add_parser("worker")
    work.add_argument("mode", choices=MODES)
    work.add_argument("capture", choices=("boards", "clocks"))
    run = commands.add_parser("measure")
    run.add_argument("host", choices=("mac", "linux"))
    for cmd in (work, run):
        for key in ("runtime", "official", "catalog"):
            cmd.add_argument(key, type=lambda value: Path(value).resolve())
    run.add_argument("output", type=Path)
    audit = commands.add_parser("check")
    audit.add_argument("host", choices=("mac", "linux"))
    args = vars(parser.parse_args())
    command = args.pop("command")
    if command == "worker":
        args["capture"] = args["capture"] == "boards"
        print(json.dumps(worker(**args)))
    elif command == "measure":
        measure(**args)
    else:
        print(json.dumps(report(**args), indent=2))
