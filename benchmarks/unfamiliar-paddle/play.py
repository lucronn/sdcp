"""Play a saved notebook and archive the original JPEG observations delivered by the gateway."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sys


def play(project, kit, notebook, output, game, minutes, day, seed_salt=None, *, published=False, cave_digs=False, profile_decisions=False):
    from datetime import date
    from types import SimpleNamespace

    sys.path[:0] = [str(project), str(kit)]
    os.environ.update(
        GGA_ROOT=str(kit), GGA_HEADLESS="1", GGA_GAMES=game, GGA_MINUTES=str(minutes)
    )
    import practice_notebook as practice
    from kaggle_evaluation import gga_gateway

    original = gga_gateway.GGAGateway._observation_request
    pictures = output / "pictures"
    history = []
    pending = {}

    def observed(gateway, packet, tools):
        info = packet["info"]
        if not published:
            assert not {"title", "game_id", "genre"}.intersection(info)
        recent = []
        for elapsed, jpg in packet["frames"]:
            key = sha256(jpg).hexdigest()
            pending.setdefault(key, bytes(jpg))
            recent.append([elapsed, key])
        current = bytes(packet["image"])
        key = sha256(current).hexdigest()
        pending.setdefault(key, current)
        history.append(
            dict(
                frame=packet["frame"],
                seconds=packet["elapsed_s"],
                image=key,
                recent=recent,
                held=packet["held"],
                info=info if not history else None,
            )
        )
        return original(gateway, packet, tools)

    gga_gateway.GGAGateway._observation_request = observed
    try:
        args = SimpleNamespace(
            games=game,
            minutes=minutes,
            notebook=notebook,
            output=output,
            practice_date=date.fromisoformat(day),
            practice_seed_salt=seed_salt,
            hash_frames=True,
            cave_digs=(published or cave_digs) and game == "cavebots",
            maze_motion=False,
            reuse_tool_catalog=True,
            profile_decisions=profile_decisions,
        )
        practice.practice(args, kit)
    finally:
        gga_gateway.GGAGateway._observation_request = original
        if output.is_dir():
            pictures.mkdir()
            for key, jpeg in pending.items():
                (pictures / (key + ".jpg")).write_bytes(jpeg)
            # Readers can open this manifest as soon as the capture is complete.
            manifest = output / "pictures.json"
            pending_manifest = output / "pictures.json.tmp"
            pending_manifest.write_text(json.dumps(history, separators=(",", ":")) + "\n")
            pending_manifest.replace(manifest)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("project", "kit", "notebook", "output"):
        p.add_argument(name, type=lambda s: Path(s).resolve())
    p.add_argument("game")
    p.add_argument("--minutes", type=float, default=0.5)
    p.add_argument("--day", default="2026-12-19")
    p.add_argument("--seed-salt")
    p.add_argument("--published", action="store_true", help="Record an organizer-published game with its normal info fields")
    p.add_argument("--cave-digs", action="store_true", help="Record pictured excavation evidence in an anonymous Cavebots run")
    p.add_argument("--profile-decisions", action="store_true", help="Measure request preparation, participant time and reply delivery")
    args = p.parse_args()
    play(
        args.project,
        args.kit,
        args.notebook,
        args.output,
        args.game,
        args.minutes,
        args.day,
        args.seed_salt,
        published=args.published,
        cave_digs=args.cave_digs,
        profile_decisions=args.profile_decisions,
    )
