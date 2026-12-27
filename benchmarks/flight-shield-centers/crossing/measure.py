"""Compare crossing warnings to pictured reserve changes in original flights."""
from argparse import ArgumentParser
from collections import Counter
from math import dist
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
TRACK = HERE.parent / "tracking"
sys.path.insert(0, str(TRACK))
from tracking import EARLIER, SELECTED, decode, load_agent, load_original, read, verify_kit

CASES = ("d-selected", "i-trial", "g-selected", "h-selected", "i-selected", "j-selected")


def inputs(case, role, earlier, cache):
    if case in ("d", "g", "h"):
        receipt = read(EARLIER / f"{case}.json")["selected"]
        rows, _ = load_original(earlier, case)
    else:
        from games import recording
        from verify_pairs import unpack
        receipt = read(TRACK / "results.json")["pairs"][case][role]
        with recording(case, cache) as archive:
            raw, photos = unpack(archive, case)[role]
        original = json.loads(raw["practice.json"])
        assert original["seed"] == receipt["seed"] and original["notebook_sha256"] == receipt["notebook"]
        rows, _ = decode(raw, photos)
    assert receipt["clean_clock"] and receipt["clean_receipts"] == 423
    return rows, receipt


def keys(row):
    steps = row["params"].get("steps") or []
    if not steps or row["tool"] != "sequence":
        return None
    state = steps[0].get("keys")
    if state is None or any(s.get("keys") != state for s in steps):
        return None
    return state


def exclude(obs, row, last, ship):
    if last is None or last[0] is None or ship is None:
        return "missing_hull_or_first_turn"
    if dist(ship, last[0]) > 15:
        return "discontinuous_hull"
    ack = obs.last_action or {}
    held = obs.held.get("keys")
    if (keys(row) is None or held is None or last[2] is None or sorted(last[2]) != sorted(held)
            or not set(held) <= set("wasd") or {"w", "s"} <= set(held) or {"a", "d"} <= set(held)
            or not ack.get("ok") or ack.get("tool") != "sequence" or ack.get("frame") != obs.frame
            or obs.frame != last[3]+4 or abs(obs.elapsed_s-last[4]-.2) > 1e-6
            or not obs.frame-4 < ack.get("run_frame", -1) <= obs.frame
            or any(ack.get(k) for k in ("dropped", "error", "refused", "replaced", "notice"))):
        return "keys_or_clock"
    return None


def measure(rows, module):
    from route import approaching_rivals, crossing_route, flight_rivals

    pilot = module.Agent()
    warnings = {"moving": [], "stationary": []}
    excluded = Counter()
    tracked = 0
    last = None
    try:
        for obs, row in rows:
            action = pilot.step(obs, [])
            assert (action.tool, action.params) == (row["tool"], row["params"])
            # Reconstruct the same thumbnail and masks used by choose().
            image, size = module.game_frame(obs.image)
            assert size == (1600, 1000) and image.size == (200, 125)
            rgb = image.split()
            ship = module.player_ship(*rgb, module.white_pixels(*rgb))
            rivals = flight_rivals(module.wing_pixels(*rgb))
            reason = exclude(obs, row, last, ship)
            if reason:
                excluded[reason] += 1
            else:
                threats = approaching_rivals(last[1], rivals, ship)
                tracked += bool(threats)
                drift = tuple(a-b for a, b in zip(ship, last[0]))
                fixed = [(x, y, 0, 0) for x, y, _, _ in threats]
                for method, objects in (("moving", threats), ("stationary", fixed)):
                    alternate = crossing_route(ship, obs.held["keys"], drift, keys(row), objects)
                    if alternate:
                        warnings[method].append(dict(frame=obs.frame, ship=ship, held=obs.held["keys"],
                                                      original=keys(row), rivals=objects, alternative=alternate))
            last = ship, rivals, keys(row), obs.frame, obs.elapsed_s
    finally:
        if pilot.frame_decoder:
            pilot.frame_decoder.shutdown()
    return dict(turns=len(rows), exclusions=dict(excluded), eligible=len(rows)-sum(excluded.values()),
                with_nearby_track=tracked, warnings=warnings)


def report(name, kit, source, earlier, cache=None):
    if not __debug__:
        raise RuntimeError("Use Python with assertions enabled")
    verify_kit(kit)
    case, role = name.split("-")
    sys.path[:0] = [str(source), str(kit)]
    module = load_agent(source, read((SELECTED if role == "selected" else TRACK) / "package.json"), "pilot")
    rows, receipt = inputs(case, role, earlier, cache)
    result = measure(rows, module)
    # Read the losses only after the player has finished.
    losses = [e["frame"] for e in receipt["transitions"]]
    assert len(losses) == receipt["reserve_losses"]
    flags = {}
    for method, changes in result["warnings"].items():
        matches = {str(t): [w["frame"] for w in changes if t-w["frame"] in (8, 12)] for t in losses}
        flags[method] = dict(signals=len(changes), near_loss=sum(bool(v) for v in matches.values()),
                             matched_signals=sum(len(v) for v in matches.values()), by_loss=matches)
    return dict(camera=name, confirmed_losses=len(losses), methods=flags, **result)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("name", choices=CASES)
    for field in ("kit", "source", "earlier"):
        cli.add_argument(field, type=Path)
    cli.add_argument("--cache", type=Path)
    print(json.dumps(report(**vars(cli.parse_args())), indent=2, allow_nan=False))
