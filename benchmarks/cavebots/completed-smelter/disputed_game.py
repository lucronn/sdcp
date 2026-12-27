"""Keep the original camera packets around construction orders in a practice game."""
from datetime import date
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace


CASES = {
    "august": (date(2026, 8, 16), "mine-full-shift-aug16", 7.5),
    "november": (date(2026, 11, 3), "first-known-mine-nov03", 1.0),
}


def play(source, kit, notebook, destination, case="august"):
    day, salt, minutes = CASES[case]
    sys.path[:0] = [str(source), str(kit)]
    os.environ.update(GGA_ROOT=str(kit), GGA_HEADLESS="1", GGA_GAMES="cavebots", GGA_MINUTES=str(minutes))
    import practice_notebook as practice
    from kaggle_evaluation.gga_gateway import GGAGateway

    prepare = GGAGateway._observation_request
    record = practice.Observations.record

    def keep_camera(gateway, observation, tools):
        gateway.pending_observation["order_cameras"] = observation["frames"]
        return prepare(gateway, observation, tools)

    cameras = []
    through = -1
    photo_dir = destination / "pictures"
    saved = set()

    def capture(witness, log, packet, reply, elapsed_ms):
        nonlocal through
        record(witness, log, packet, reply, elapsed_ms)
        frame = packet["frame"]
        if reply["tool"] == "press_key" and reply["params"] == {"key": "q"}:
            through = frame + 32
        entry = {"frame": frame, "held": packet["held"], "image": sha256(packet["image"]).hexdigest()}
        if frame <= through:
            photo_dir.mkdir(exist_ok=True)
            recent = []
            frames = packet["order_cameras"]
            assert [round(t * 20) for t, _ in frames] == list(range(frame - 3, frame + 1))
            for t, data in frames:
                digest = sha256(data).hexdigest()
                recent.append([t, digest])
                if digest not in saved:
                    (photo_dir / (digest + ".jpg")).write_bytes(data)
                    saved.add(digest)
            assert recent[-1][1] == entry["image"]
            entry["recent"] = recent
        cameras.append(entry)

    GGAGateway._observation_request = keep_camera
    practice.Observations.record = capture
    try:
        args = SimpleNamespace(games="cavebots", minutes=minutes, notebook=notebook, output=destination,
                               practice_date=day, practice_seed_salt=salt,
                               hash_frames=True, cave_digs=True, maze_motion=False, reuse_tool_catalog=True)
        practice.practice(args,kit)
    finally:
        practice.Observations.record = record
        GGAGateway._observation_request = prepare
        # The organizer can cap a slow render after it has written practice.json.
        if cameras and (destination / "practice.json").is_file():
            (destination / "pictures.json").write_text(json.dumps(cameras, separators=(",",":")) + "\n")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "kit", "notebook", "destination"):
        parser.add_argument(name, type=lambda text: Path(text).resolve())
    parser.add_argument("--case", choices=CASES, default="august")
    play(**vars(parser.parse_args()))
