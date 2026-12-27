"""Replay each installed notebook in its own process and count purchase JPEG reads."""
from contextlib import ExitStack
from functools import wraps
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from build import PARENT


def read(path):
    return json.loads(path.read_bytes())


def replay(package, kit, recordings):
    sys.path[:0] = [str(package), str(kit)]
    from benchmark import installed, new_player
    from build_read_diagnostic import pictures
    import jpeg_rows
    module = installed(package, "published_cave_reader")
    diagnostic = read(HERE.parent / "build-read-diagnostic.json")
    result = {}
    for name, recording in zip(("august", "november"), recordings, strict=True):
        player = new_player(module)
        purchase_frames = set(diagnostic[name]["passes"][0]["frames"])
        purchases = {}
        depth = calls = 0

        def count(decode):
            @wraps(decode)
            def measured(*args, **kwargs):
                nonlocal depth, calls
                if depth == 0:
                    calls += 1
                depth += 1
                try:
                    return decode(*args, **kwargs)
                finally:
                    depth -= 1
            return measured

        with ExitStack() as stack:
            for owner, field in ((jpeg_rows, "read_rows"), (jpeg_rows, "read_bands"),
                                 (jpeg_rows, "read_frame"), (jpeg_rows.SampledRowPlan, "decode")):
                stack.enter_context(patch.object(owner, field, count(getattr(owner, field))))
            for turns, (obs, control) in enumerate(pictures(recording), 1):
                calls = 0
                action = player.step(obs, [])
                assert (action.tool, action.params) == control, (name, obs.frame, control)
                if obs.frame in purchase_frames:
                    pixels = player.cave.hud_pixels
                    balances = player.cave.hud_balances
                    assert pixels and balances
                    purchases[obs.frame] = {"decodes": calls, "inventory": balances,
                                            "pixels": sha256(pixels).hexdigest()}
        assert set(purchases) == purchase_frames and turns == 2999
        result[name] = {"turns": turns, "purchases": purchases}
    return result


def compare(selected, trial, kit, recordings):
    results = []
    for package, manifest in ((selected, PARENT), (trial, HERE)):
        expected = read(manifest / "package.json")["notebook"]
        assert sha256((package.parent / "sdcp-contest.ipynb").read_bytes()).hexdigest() == expected
        command = [sys.executable, __file__, "--worker", package, kit, *recordings]
        results.append(json.loads(subprocess.check_output(command)))
    summary = {}
    for name in ("august", "november"):
        before, after = (result[name] for result in results)
        first, second = before["purchases"], after["purchases"]
        assert first.keys() == second.keys()
        assert before["turns"] == after["turns"] == 2999
        for frame, old in first.items():
            new = second[frame]
            assert (old["decodes"], new["decodes"]) == (2, 1)
            assert old["inventory"] == new["inventory"] and old["pixels"] == new["pixels"]
        summary[name] = {"turns": before["turns"], "purchase_frames": list(map(int, first)),
                         "selected_decodes": sum(r["decodes"] for r in first.values()),
                         "trial_decodes": sum(r["decodes"] for r in second.values())}
    return summary


if __name__ == "__main__":
    if len(sys.argv) != 6:
        raise SystemExit("Supply selected install, trial install, organizer kit, August and November recordings")
    if sys.argv[1] == "--worker":
        package, kit, *recordings = map(Path, sys.argv[2:])
        result = replay(package, kit, recordings)
    else:
        selected, trial, kit, *recordings = map(Path, sys.argv[1:])
        result = compare(selected, trial, kit, recordings)
    print(json.dumps(result, indent=2))
