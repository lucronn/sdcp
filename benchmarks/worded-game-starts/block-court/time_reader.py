"""Measure falling-block decisions on the same two recorded streams using process CPU."""

import argparse
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import statistics
import sys
from time import process_time_ns
from types import SimpleNamespace

from score import HERE, Episode, read


def load_player(source, name):
    sys.path.insert(0, str(source))
    spec = spec_from_file_location("blocks_" + name, source / "falling_blocks.py")
    module = module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module.BlockPlayer


def timing(control, trial):
    identities = read(HERE / "identity.json")
    pitched = read(HERE / "picture-fit/identity.json")
    classes = {}
    for role, path, expected in (
        ("start_only", control, identities["prior_source"]),
        ("picture_fit", trial, pitched["trial_source"]),
    ):
        assert sha256((path / "falling_blocks.py").read_bytes()).hexdigest() == expected
        classes[role] = load_player(path, role)
    games = {}
    for layout, folder in (
        ("A", HERE.parent / "blocks-trial"),
        ("B", HERE / "B-start-only"),
    ):
        run = Episode(folder, identities["start_only"])
        # Start at the first decision in which the live game has received Space.
        start = next(
            r["frame"]
            for r in run.rows
            if r["previous"].get("tool") == "press_key" and r["previous"].get("ok")
        )
        packets = [
            SimpleNamespace(
                image=run.images[p["image"]],
                frame=p["frame"],
                elapsed_s=p["seconds"],
                info=run.packets[0]["info"],
                last_action=row["previous"],
            )
            for p, row in zip(run.packets, run.rows, strict=True)
            if p["frame"] >= start
        ]
        times = {key: [] for key in classes}
        decisions = {}
        for repeat in range(5):
            sequence = list(classes) if repeat % 2 == 0 else list(reversed(classes))
            for key in sequence:
                player = classes[key](
                    ("ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown")
                )
                cpu = process_time_ns()
                actions = [player.decide(obs) for obs in packets]
                ms = (process_time_ns() - cpu) / 1e6
                digest = sha256(
                    json.dumps(actions, separators=(",", ":")).encode()
                ).hexdigest()
                assert digest == decisions.setdefault(key, digest)
                if repeat:
                    times[key].append(round(ms, 3))
        med = {
            key: round(statistics.median(values), 3) for key, values in times.items()
        }
        games[layout] = dict(
            decisions=len(packets),
            input_picture_digest=sha256(
                b"".join(sha256(obs.image).digest() for obs in packets)
            ).hexdigest(),
            action_digests=decisions,
            process_cpu_ms=times,
            median_total_cpu_ms=med,
            reduction_percent=round(
                100 * (1 - med["picture_fit"] / med["start_only"]), 1
            ),
        )
    return games


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("control", type=Path)
    cli.add_argument("trial", type=Path)
    args = cli.parse_args()
    print(json.dumps(timing(args.control.resolve(), args.trial.resolve()), indent=2))
