"""Replay supplied observations including active programs, then check each extra tap."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
import tarfile

from make import HERE, PREVIOUS

sys.path.insert(0, str(PREVIOUS))
from replay import load, packets

PAIRS = (("selected", "reveal"), ("descent", "combined"))


def play(path, control, experiment, logged_role):
    with tarfile.open(path) as stream:
        frames = json.load(stream.extractfile("pictures.json"))
    events = []
    first = True
    observations = []
    for packet, (obs, logged) in zip(frames, packets(path), strict=True):
        obs.program = packet["program"]
        if first:
            keys = control.block_keys(obs.info["controls"], obs.info["description"])
            old, new = control.BlockPlayer(keys), experiment.BlockPlayer(keys)
            first = False
        earlier = old.previous_cells
        baseline = old.decide(obs)
        updated = new.decide(obs)
        chosen = baseline if logged_role == "control" else updated
        assert chosen == logged, (path.name, obs.frame, chosen, logged)
        assert (old.pile, old.previous_cells) == (new.pile, new.previous_cells)
        pile = old.pile
        piece = old.previous_cells - pile if pile is not None and pile <= old.previous_cells else set()
        observations.append((obs.frame, pile, piece))
        if baseline == updated:
            continue
        assert baseline == ("skip", {}) and updated == ("press_key", {"key": "ArrowDown"})
        assert pile and pile == earlier and min(y for _, y in pile) >= 8
        assert len(piece) in (2, 3) and control.connected(piece) and all(y == 0 for _, y in piece)
        assert obs.last_action["tool"] == "skip" and obs.last_action["ok"]
        assert not obs.held["keys"] and not obs.held["buttons"]
        assert all(not step["keys"] and not step["buttons"] for step in obs.program)
        events.append(dict(frame=obs.frame, image=packet["image"], strip=sorted(piece)))

    for event in events:
        tick = event["frame"]
        _, base, strip = observations[tick // 4 - 1]
        for frame, seen, shape in observations[tick // 4:]:
            if seen != base or shape != strip:
                if seen == base and len(shape) == 4 and control.connected(shape):
                    event["full_frame"] = frame
                    event["wait_s"] = (frame - tick) / 20
                break
    observed = [r["wait_s"] for r in events if "wait_s" in r]
    return dict(archive_sha256=sha256(path.read_bytes()).hexdigest(), replies=len(observations),
                taps=len(events), observed=len(observed), total_wait_s=round(sum(observed), 2),
                entries=events)


def check(args):
    sys.path.insert(0, str(args.selected))
    sources = {r: getattr(args, r) for pair in PAIRS for r in pair}
    hashes = json.loads((HERE / "protocol.json").read_bytes())["modules"]
    for role, root in sources.items():
        assert sha256((root / "falling_blocks.py").read_bytes()).hexdigest() == hashes[role]
    modules = {r: load(r, root) for r, root in sources.items()}
    report = {}
    for ctrl, variant in PAIRS:
        if args.archived:
            old = "selected" if ctrl == "selected" else "trial"
            for case in ("a", "b"):
                name = f"{case}-{old}"
                path = PREVIOUS / f"{name}.tar.xz"
                report[name] = play(path, modules[ctrl], modules[variant], "control")
        else:
            for case in ("c", "d"):
                for role in (ctrl, variant):
                    name = f"{case}-{role}"
                    path = HERE / f"{name}.tar.xz"
                    logged = "control" if role == ctrl else "experiment"
                    report[name] = play(path, modules[ctrl], modules[variant], logged)
    return report


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for pair in PAIRS:
        for role in pair:
            parser.add_argument(role, type=Path)
    parser.add_argument("--archived", action="store_true")
    parser.add_argument("--check", action="store_true")
    options = parser.parse_args()
    report = check(options)
    if options.check:
        path = HERE / ("earlier.json" if options.archived else "controls.json")
        assert json.loads(json.dumps(report)) == json.loads(path.read_bytes())
        print(sum(r["replies"] for r in report.values()), "replayed")
    else:
        print(json.dumps(report, indent=2))
