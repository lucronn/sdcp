"""Replay a frozen navigator from original opening JPEGs and its recorded optical inputs."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
LOAD_PLAYER = run_path(str(HERE.parents[2] / "replay_prefix.py"))["load_player"]


def original_image(run, frame, digest):
    names = [run / f"opening/{frame:05}.jpg", run / f"fork-{frame}.jpg"]
    names.extend(run / folder / (digest + ".jpg") for folder in ("terrain-pictures", "gap-pictures", "junction", "pictures"))
    for path in (*names, *run.glob("*.jpg"), *run.glob("opening/*.jpg")):
        if path.is_file():
            jpeg = path.read_bytes()
            if sha256(jpeg).hexdigest() == digest:
                return jpeg
    return None


def replay(book, run, kit, stop, junction=None):
    expected = json.loads((HERE.parents[1] / "identity.json").read_bytes())
    identity = sha256(book.read_bytes()).hexdigest()
    startup = json.loads((run / "notebook/listening.json").read_bytes())
    assert startup["notebook_sha256"] == identity == expected["candidate"]
    assert sha256((run / "notebook/agent.py").read_bytes()).hexdigest() == expected["agent_sha256"]
    agent = LOAD_PLAYER(book, kit, run / "notebook")
    navigator = agent.DungeonNavigator()
    info = json.loads((kit / "games.json").read_bytes())["games"]["blarglike"]
    matched = partial = 0
    digest = sha256()
    report = dict(notebook=identity, requested_frame=stop, status="end_of_ledger")
    calls = []
    original = agent.bank_adjacent_stairs

    def trace_stairs(cells, at, stairs, charge, proposed):
        action = original(cells, at, stairs, charge, proposed)
        if frame == junction:
            calls.append(dict(frame=frame, player=at, stairs=stairs, charge=charge,
                              proposed=proposed, returned=action))
        return action

    agent.bank_adjacent_stairs = trace_stairs
    with (run / "turns.jsonl").open() as log:
        for row in map(json.loads, log):
            frame = row["frame"]
            if frame != (matched + 1) * 4:
                report.update(status="missing_delivery", frame=(matched + 1) * 4)
                break
            obs = SimpleNamespace(frame=frame, elapsed_s=row["seconds"], last_action=row["previous"],
                                  info=dict(info, width=1600, height=1000, grid_frames=4, fps=20,
                                            remaining_s=600-row["seconds"]))
            if frame <= 240 or frame == junction:
                path = run / (f"opening/{frame:05}.jpg" if frame <= 240 else f"fork-{frame}.jpg")
                obs.image = path.read_bytes() if path.is_file() else original_image(run, frame, row["image_sha256"])
                if obs.image is None:
                    report.update(status="unavailable_jpeg", frame=frame, image=row["image_sha256"])
                    break
                assert sha256(obs.image).hexdigest() == row["image_sha256"]
            else:
                cells, hud = row.get("maze_tiles"), row.get("hud")
                if cells is None or hud is None:
                    if "maze_scene" not in row:
                        obs.image = original_image(run, frame, row["image_sha256"])
                        if obs.image is None:
                            report.update(status="unavailable_scene", frame=frame, image=row["image_sha256"])
                            break
                    else:
                        cells, hud = row["maze_scene"]["cells"], row["maze_scene"]["hud"]
                        partial += 1
                if cells is not None and hud is not None:
                    obs.image = bytes.fromhex(row["image_sha256"])
                    navigator.last_image = obs.image
                    navigator.last_scene = list(cells), dict(hud)
                    navigator.readings.terrain_view = None
            action = navigator.step(obs)
            if (action.tool, action.params) != (row["tool"], row["params"]):
                report.update(status="different_action", frame=frame, recorded=[row["tool"], row["params"]],
                              replayed=[action.tool, action.params])
                break
            digest.update(json.dumps([frame, row["image_sha256"], action.tool, action.params],
                                     sort_keys=True, separators=(",", ":")).encode() + b"\n")
            matched += 1
            if frame == stop:
                report["status"] = "matched"
                break
    report.update(matching_turns=matched, partial_readings_used=partial, controls_sha256=digest.hexdigest(),
                  stairs_calls=calls)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("book", "run", "kit"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--stop", type=int, default=11996)
    parser.add_argument("--junction", type=int)
    print(json.dumps(replay(**vars(parser.parse_args())), indent=2))
