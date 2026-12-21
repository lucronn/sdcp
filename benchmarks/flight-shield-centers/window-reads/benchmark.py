"""Compare complete installed and trial notebook readings from original flight JPEGs."""

import argparse
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
import json
from multiprocessing import get_context
import os
from pathlib import Path
import platform
from statistics import median
import sys
import tarfile
from tempfile import TemporaryDirectory
from time import thread_time_ns
import traceback

BOOKS = {
    "installed": "0b28ab9769e38b9d430ab9095903fd70999251561d921e195ac33006819d7f97",
    "direct": "d08e6569aa4d42f8aca8b4be0d18f0a11d6c8ce5f2be292a9a0bf0d99f26257e",
}
CASES = {
    "mac": ("navigation-h-parent", "hull-center-navigation-h"),
    "linux": ("holdout-b-parent", "shield-centers-holdout-b"),
}


def materialize(book, arm, folder):
    contents = book.read_bytes()
    assert sha256(contents).hexdigest() == BOOKS[arm]
    cells = [
        "".join(c["source"])
        for c in json.loads(contents)["cells"]
        if c["cell_type"] == "code"
    ]
    os.chdir(folder)
    sys.path.insert(0, str(folder))
    for cell in cells:
        first, _, source = cell.partition("\n")
        if first.startswith("%%writefile "):
            name = first.split(maxsplit=1)[1]
            assert name == Path(name).name and name.endswith(".py")
            Path(name).write_text(source)
    (native,) = (cell for cell in cells if "results = build_native_helpers(" in cell)
    with redirect_stdout(StringIO()):
        context = {}
        exec(native, context)
    assert context["results"]["mask_windows_v1.so"]
    import agent, mask_windows

    assert mask_windows.native_components() is not None
    if arm == "direct":
        assert mask_windows.native_shield_reader() is not None
    return agent


def worker(connection, arm, book, root, case):
    try:
        with TemporaryDirectory() as temporary:
            module = materialize(book, arm, Path(temporary))
            folder = root / "cases" / case
            rows = [
                json.loads(line)
                for line in (folder / "turns.jsonl").read_text().splitlines()
            ]
            data, boards = [], []
            for row in rows:
                key = row["image_sha256"]
                jpg = (root / "pictures" / (key + ".jpg")).read_bytes()
                assert sha256(jpg).hexdigest() == key and len(jpg) == row["image_bytes"]
                image, _ = module.game_frame(jpg)
                rgb = image.split()
                boards.append((*rgb, module.white_pixels(*rgb)))
                data.append(jpg)
            info = {"game_id": "asteroid_capitalist"}
            consecutive = [False] + [
                0.15 <= b["seconds"] - a["seconds"] <= 0.25
                for a, b in zip(rows, rows[1:])
            ]

            def readings():
                return [sorted(module.flight_shields(*planes)) for planes in boards]

            def choices():
                actor = module.Agent()
                return [
                    actor.choose(image, info, consecutive=adjacent)
                    for image, adjacent in zip(data, consecutive, strict=True)
                ]

            observed = readings()
            actions = [(c.reason, c.point, c.keys) for c in choices()]
            if arm == "direct":
                original_helper = module.shield_centers
                try:
                    module.shield_centers = lambda *planes: None
                    assert readings() == observed
                    assert [(c.reason, c.point, c.keys) for c in choices()] == actions
                finally:
                    module.shield_centers = original_helper
            connection.send((observed, actions))
            while True:
                operation = connection.recv()
                if operation == "stop":
                    return
                fn = {"shields": readings, "choose": choices}[operation]
                start = thread_time_ns()
                fn()
                connection.send((thread_time_ns() - start) / len(data) / 1000)
    except BaseException:
        connection.send({"error": traceback.format_exc()})
        raise


def receive(connection):
    if not connection.poll(180):
        raise TimeoutError("Notebook replay worker did not reply")
    item = connection.recv()
    if isinstance(item, dict) and "error" in item:
        raise RuntimeError(item["error"])
    return item


def run(args):
    case, salt = CASES[args.host]
    with (
        TemporaryDirectory() as directory,
        tarfile.open(args.archive, "r:gz") as archive,
    ):
        root = Path(directory)
        archive.extractall(root, filter="data")
        receipt = json.loads((root / "cases" / case / "practice.json").read_bytes())
        assert (
            receipt["notebook_sha256"] == BOOKS["installed"]
            and receipt["practice_seed_salt"] == salt
        )
        context = get_context("spawn")
        connections, processes, comparisons = {}, [], {}
        try:
            for arm, notebook in (
                ("installed", args.parent),
                ("direct", args.candidate),
            ):
                local, remote = context.Pipe()
                process = context.Process(
                    target=worker, args=(remote, arm, notebook.resolve(), root, case)
                )
                process.start()
                remote.close()
                processes.append(process)
                connections[arm] = local
                comparisons[arm] = receive(local)
            assert comparisons["installed"] == comparisons["direct"]
            shields, actions = comparisons["installed"]
            assert len(shields) == len(actions) == receipt["steps"] == 449

            def signature(values):
                return sha256(
                    json.dumps(values, separators=(",", ":")).encode()
                ).hexdigest()

            readings = dict(
                host=args.host,
                notebooks=BOOKS,
                source_case=case,
                seed=receipt["seed"],
                frames=len(actions),
                shield_observations=sum(map(len, shields)),
                pictures_with_shields=sum(map(bool, shields)),
                shields_sha256=signature(shields),
                choices_sha256=signature(actions),
                exact=True,
                portable_exact=True,
            )
            if args.check:
                recorded = json.loads(args.check.read_bytes())
                assert all(recorded[key] == value for key, value in readings.items())
                for name, minimum in (("shields", 0.35), ("choose", 0.03)):
                    timing = recorded["timing"][name]
                    pairs = timing["paired_us_per_frame"]
                    assert len(pairs) == recorded["rounds"] >= 10
                    assert all(
                        list(pair)
                        == (
                            ["direct", "installed"]
                            if i % 2
                            else ["installed", "direct"]
                        )
                        and all(value > 0 for value in pair.values())
                        for i, pair in enumerate(pairs)
                    )
                    assert timing["median_us"] == {
                        arm: median(pair[arm] for pair in pairs) for arm in BOOKS
                    }
                    reduction = median(
                        1 - pair["direct"] / pair["installed"] for pair in pairs
                    )
                    assert reduction == timing["median_paired_reduction"]
                    assert (reduction >= minimum) == recorded["gates"][name]
                assert recorded["passed"] == all(recorded["gates"].values())
                return readings

            def batch(arm, name):
                connections[arm].send(name)
                return receive(connections[arm])

            summaries = {}
            for operation in ("shields", "choose"):
                for arm in connections:
                    batch(arm, operation)
                pairs = []
                for i in range(args.rounds):
                    order = (
                        tuple(connections)
                        if i % 2 == 0
                        else tuple(reversed(connections))
                    )
                    pairs.append({arm: batch(arm, operation) for arm in order})
                summaries[operation] = {
                    "median_us": {
                        arm: median(p[arm] for p in pairs) for arm in connections
                    },
                    "median_paired_reduction": median(
                        1 - p["direct"] / p["installed"] for p in pairs
                    ),
                    "paired_us_per_frame": pairs,
                }
            gates = dict(
                shields=summaries["shields"]["median_paired_reduction"] >= 0.35,
                choose=summaries["choose"]["median_paired_reduction"] >= 0.03,
            )
            return dict(
                **readings,
                os=platform.system(),
                machine=platform.machine(),
                python=platform.python_version(),
                rounds=args.rounds,
                clock="thread_time_ns",
                timing=summaries,
                gates=gates,
                passed=all(gates.values()),
            )
        finally:
            for pipe in connections.values():
                try:
                    pipe.send("stop")
                except (BrokenPipeError, OSError):
                    pass
                pipe.close()
            for process in processes:
                process.join(10)
                if process.is_alive():
                    process.terminate()
                    process.join()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parent", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--host", required=True, choices=CASES)
    parser.add_argument("--rounds", type=int, default=12)
    parser.add_argument(
        "--check",
        type=Path,
        help="Replay decisions and verify an existing timing record",
    )
    args = parser.parse_args()
    if args.rounds < 10:
        parser.error("At least ten paired measurements are required")
    print(json.dumps(run(args), indent=2))
