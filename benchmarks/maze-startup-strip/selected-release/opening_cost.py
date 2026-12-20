"""Compare the two installed maze releases on recorded openings and fresh gateway games."""
import argparse
import gzip
from hashlib import sha256
import json
from math import ceil
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
STRIP = HERE.parent
RELEASE = (STRIP.parent / "maze-bank-stairs/nearby-flower/exact-reader/independent"
           / "exit-reserve/short-rescue/three-move-detour/food-value")
sys.path.insert(0, str(STRIP))
from live import accepted, result as compare_live
from replay import load_tape

ROLES = ("parent", "candidate")
ARROWS = {"ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight"}


def load(path):
    raw = path.read_bytes()
    return json.loads(gzip.decompress(raw) if path.suffix == ".gz" else raw)


def identities():
    expected = load(RELEASE / "release-identity.json")
    ids = load(HERE / "identity.json")
    assert ids == {**{k: expected[k] for k in ("parent", "candidate", "parent_agent", "parent_module")},
                   "candidate_agent": expected["agent"], "candidate_module": expected["module"]}
    for host in ("mac", "linux"):
        receipt = load(RELEASE / "selected" / f"{host}.json")
        assert receipt["prior"] == ids["parent"] and receipt["current"] == receipt["rebuilt"] == ids["candidate"]
    proof = load(RELEASE / "linux-gates.json")
    assert proof["profile"] == "kvm"
    assert [(g["script"], g["exit"]) for g in proof["gates"]] == [
        (f"tests/verify_phase_{i}.sh", 0) for i in range(1, 7)]
    return ids


def costs(pairs, frames):
    values = {
        role: [sum(r["cpu"] for r in pair[role] if r["frame"] in frames) for pair in pairs]
        for role in ROLES
    }
    before, after = (median(values[role]) for role in ROLES)
    return {"previous_ms": round(before / 1e6, 3), "selected_ms": round(after / 1e6, 3),
            "reduction_pct": round(100 * (1 - after / before), 1),
            "faster_pairs": sum(b > a for b, a in zip(values["parent"], values["candidate"]))}


def replay_report(host):
    ids = identities()
    raw = load(HERE / f"{host}-pairs.json.gz")
    assert raw["host"] == host and raw["notebooks"] == ids and len(raw["pairs"]) == 5
    native = raw["native_jpeg_sha256"]
    assert set(native) == set(ROLES) and all(len(bytes.fromhex(s)) == 32 for s in native.values())
    assert raw["opening_pictures_sha256"] == sha256((STRIP / "opening-pictures.tar.gz").read_bytes()).hexdigest()
    assert raw["opening_turns_sha256"] == sha256((STRIP / "openings.json.gz").read_bytes()).hexdigest()
    catalog = STRIP.parent / "maze-exact-reuse/selected-notebook/opening-fields.json"
    assert raw["catalog_sha256"] == sha256(catalog.read_bytes()).hexdigest()
    games, images = load_tape()
    assert games["opening-check"]["turns"][-1]["image_sha256"] == load(STRIP / "foundation.json")["stress_picture"]
    results = {}
    for name, game in games.items():
        rows = game["turns"]
        frames = [r["frame"] for r in rows]
        assert frames == list(range(4, len(rows) * 4 + 1, 4))
        assert all(r["image_sha256"] in images and r["fps"] == 20 for r in rows)
        assert all(accepted(right, left) for left, right in zip(rows, rows[1:]))
        pairs = [{role: pair[role][name] for role in ROLES} for pair in raw["pairs"]]
        scene_reads = set()
        for pair in pairs:
            for role in ROLES:
                sample = pair[role]
                assert len(sample) == len(rows)
                for timed, turn in zip(sample, rows):
                    assert all(timed[k] == turn[k] for k in ("frame", "image_sha256", "tool", "params")), (
                        host, name, role, turn["frame"], "picture or control differs from recording")
                    assert timed["cpu"] > 0 and timed["wall"] > 0
                    if turn["frame"] == 4:
                        assert timed["room_frame"] is None
                    else:
                        assert (timed["room_frame"], timed["cadence"]) == (turn["frame"], turn["grid_frames"])
                scene_reads.add(tuple(r["frame"] for r in sample if r["scene_measured"]))
        assert len(scene_reads) == 1
        [observed] = scene_reads
        result = {"turns_per_player": len(rows), "scene_read_frames": list(observed),
                  "frame_12_cpu": costs(pairs, {12})}
        arrow = next((r for r in rows if r["tool"] == "press_key" and r["params"].get("key") in ARROWS), None)
        if name == "opening-check":
            assert arrow is None
        else:
            assert arrow["frame"] == 64 and frames[-1] == 96
            result.update(first_arrow_frame=arrow["frame"], game_seconds=arrow["seconds"],
                          through_first_arrow_cpu=costs(pairs, {f for f in frames if f <= arrow["frame"]}),
                          first_arrow_cpu=costs(pairs, {arrow["frame"]}), through_eight_later_cpu=costs(pairs, set(frames)))
        results[name] = result
    return dict(host=host, notebooks=ids, native_jpeg_sha256=native, alternating_pairs=len(raw["pairs"]), openings=results)


def live_report(host):
    identities()
    results = {}
    for board in ("july", "september"):
        verified = compare_live(host, board, HERE / "games", identity=HERE / "identity.json")
        comparison = verified["comparison"]
        outcome = {"date": verified["date"], "matching_pictures": comparison["same_pictures"],
                   "matching_moves_on_matching_pictures": comparison["same_moves_on_same_pictures"],
                   "identical_opening_turns": comparison["exact_opening_turns"],
                   "different_actions_on_matching_pictures": comparison["same_pictures_with_different_actions"]}
        for role, label in (("parent", "selected"), ("candidate", "candidate")):
            data = load(HERE / "games" / f"{host}-{board}-{role}.json.gz")
            turns = data["turns"]
            game = data["details"]["per_game_results"][0]
            render = game["render_stats"]
            extra = verified["extra"][role]
            arrow = next(r for r in turns if r["frame"] == extra["first_arrow"])
            relay = sorted(r["relay_ms"] for r in turns)
            slowest = max(turns, key=lambda r: r["relay_ms"])
            outcome[role] = {"delivered": len(turns), "scheduled": 149,
                             "missing_frames": extra["missing"], "bad_acknowledgements": extra["bad_acknowledgements"],
                             "first_arrow_frame": arrow["frame"], "first_arrow_game_seconds": arrow["seconds"],
                             "through_first_arrow_cpu_ms": extra["through_first_arrow_cpu_ms"],
                             "all_callbacks_cpu_ms": round(sum(r["agent_cpu_ns"] for r in turns) / 1e6, 3),
                             "gateway": {"load_wall_s": render["load_s"], "play_wall_s": render["episode_wall_s"],
                                         "game_s": game["elapsed_s"], "renderer": render["gl_renderer"]},
                             "median_relay_ms": median(relay),
                             "p95_relay_ms": relay[ceil(len(relay) * .95) - 1],
                             "slowest_reply": {"frame": slowest["frame"], "relay_ms": slowest["relay_ms"],
                                               "agent_cpu_ms": round(slowest["agent_cpu_ns"] / 1e6, 3),
                                               "agent_wall_ms": round(slowest["agent_wall_ns"] / 1e6, 3)},
                             "pictured_points": comparison[label]["score"], "peak_picture": extra["peak_picture"],
                             "organizer_row": data["practice"]["gateway_row"],
                             "registered_opening": verified["opening_replay"][role]}
        results[board] = outcome
    return dict(host=host, boards=results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("replay", "live"))
    parser.add_argument("host", choices=("mac", "linux"))
    args = parser.parse_args()
    print(json.dumps((replay_report if args.mode == "replay" else live_report)(args.host), indent=2))
