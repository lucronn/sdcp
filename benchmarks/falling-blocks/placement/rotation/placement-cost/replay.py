"""Reconstruct the two contestant modules and time them on the original game pictures."""

import argparse
from contextlib import contextmanager
import gzip
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory
from time import perf_counter_ns
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
ROTATION = HERE.parent
TRAIL = ROTATION.parents[2] / "growing-trail"
ROLES = ("previous", "candidate", "candidate", "previous")
NAMES = ("repeat", "fresh")
KEYS = ("ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown")


def patch(folder, delta):
    subprocess.run(["patch", "-s", "-p1", "-i", str(delta)], cwd=folder, check=True)


def load_module(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


@contextmanager
def players():
    ids = json.loads((HERE / "identity.json").read_bytes())
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for name, original in (
            ("growing_trail.py", TRAIL),
            ("falling_blocks.py", ROTATION.parent),
        ):
            shutil.copyfile(original / name, folder / name)
        for delta in (
            "early-turns.patch",
            "long-games/steer-when-blocked.patch",
            "pockets/room-for-the-body.patch",
            "vacated/respect-emptied-cell.patch",
        ):
            patch(folder, TRAIL / delta)
        trail = folder / "growing_trail.py"
        assert (
            sha256(trail.read_bytes()).hexdigest()
            == json.loads((TRAIL / "vacated/identity.json").read_bytes())["module"]
        )
        load_module("growing_trail", trail)
        blocks = folder / "falling_blocks.py"
        modules = {}
        for role, delta in (
            ("previous", ROTATION / "rotation.patch"),
            ("candidate", HERE / "landing-scores.patch"),
        ):
            patch(folder, delta)
            assert sha256(blocks.read_bytes()).hexdigest() == ids[role + "_module"]
            modules[role] = load_module(role + "_blocks", blocks)
        yield modules


def observations(archive):
    with tarfile.open(archive) as tape:
        files = {m.name: tape.extractfile(m).read() for m in tape if m.isfile()}
    rows = list(map(json.loads, files["turns.jsonl"].splitlines()))
    frames = json.loads(files["pictures.json"])
    assert len(rows) == len(frames) == 2999
    images = {
        Path(n).stem: buf for n, buf in files.items() if n.startswith("pictures/")
    }
    assert all(sha256(b).hexdigest() == k for k, b in images.items())
    for f, t in zip(frames, rows, strict=True):
        assert f["frame"] == t["frame"] and f["image"] == t["image_sha256"]
        obs = SimpleNamespace(
            image=images[f["image"]],
            frame=t["frame"],
            elapsed_s=t["seconds"],
            info={"grid_frames": t["grid_frames"]},
            last_action=t["previous"],
        )
        yield obs, (t["tool"], t["params"])


def measure(module, rows):
    player = module.BlockPlayer(KEYS)
    if hasattr(module, "clear_landing_scores"):
        module.clear_landing_scores.cache_clear()
    original = module.placement
    elapsed = None

    def timed(*args):
        nonlocal elapsed
        start = perf_counter_ns()
        result = original(*args)
        elapsed = perf_counter_ns() - start
        return result

    module.placement = timed
    clocks = []
    try:
        for obs, expected in rows:
            elapsed = None
            start = perf_counter_ns()
            issued = player.decide(obs)
            total = perf_counter_ns() - start
            assert issued == expected, (obs.frame, issued, expected)
            clocks.append([obs.frame, total, elapsed])
    finally:
        module.placement = original
    return clocks


def run(output):
    with players() as modules, gzip.open(output, "xt") as stream:
        for board in NAMES:
            archive = ROTATION / (board + "-rotation.tar.xz")
            rows = list(observations(archive))
            for role in ROLES:
                clocks = measure(modules[role], rows)
                print(
                    json.dumps(
                        dict(
                            board=board,
                            role=role,
                            archive=sha256(archive.read_bytes()).hexdigest(),
                            clocks=clocks,
                        ),
                        separators=(",", ":"),
                    ),
                    file=stream,
                    flush=True,
                )


def verify_actions():
    result = {}
    with players() as modules:
        for board in NAMES:
            rows = list(observations(ROTATION / (board + "-rotation.tar.xz")))
            for mod in modules.values():
                measure(mod, rows)
            ledger = [(obs.frame, action) for obs, action in rows]
            encoded = json.dumps(ledger, separators=(",", ":")).encode()
            result[board] = dict(
                matching_controls=len(rows), commands_sha256=sha256(encoded).hexdigest()
            )
    return result


def summarize(path):
    with gzip.open(path, "rt") as stream:
        passes = list(map(json.loads, stream))
    assert [(p["board"], p["role"]) for p in passes] == [
        (b, r) for b in NAMES for r in ROLES
    ]
    result = {}
    for board in NAMES:
        archive = ROTATION / (board + "-rotation.tar.xz")
        digest = sha256(archive.read_bytes()).hexdigest()
        expected = [o.frame for o, _ in observations(archive)]
        totals = []
        mask = None
        for sample in (p for p in passes if p["board"] == board):
            assert sample["archive"] == digest
            clocks = sample["clocks"]
            assert [f for f, _, _ in clocks] == expected
            active = [f for f, _, search in clocks if search is not None]
            assert active and (mask is None or mask == active)
            mask = active
            assert all(
                total > 0 and (search is None or 0 < search <= total)
                for _, total, search in clocks
            )
            totals.append(
                dict(
                    role=sample["role"],
                    controller_ns=sum(t for _, t, _ in clocks),
                    placement_ns=sum(t or 0 for _, _, t in clocks),
                )
            )
        summary = {
            key: round(
                100
                * (
                    1
                    - sum(row[key] for row in totals if row["role"] == "candidate")
                    / sum(row[key] for row in totals if row["role"] == "previous")
                ),
                2,
            )
            for key in ("controller_ns", "placement_ns")
        }
        result[board] = dict(
            controls_per_pass=len(expected),
            placements_per_pass=len(mask),
            passes=totals,
            reduction_percent=summary,
            passed=summary["controller_ns"] >= 10 and summary["placement_ns"] >= 50,
        )
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-actions", action="store_true")
    parser.add_argument("--measure", type=Path)
    parser.add_argument("--read", type=Path, default=HERE / "clocks.jsonl.gz")
    args = parser.parse_args()
    if args.measure:
        run(args.measure)
    result = (
        verify_actions()
        if args.verify_actions
        else summarize(args.measure or args.read)
    )
    print(json.dumps(result, indent=2))
