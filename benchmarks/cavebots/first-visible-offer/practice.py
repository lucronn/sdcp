"""Run one ordinary public organizer game and retain the original frames around its first Q."""
import argparse
from collections import deque
from datetime import date
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import sys
import subprocess
import tarfile
from types import SimpleNamespace


def play(source, kit, book, output, seconds, day, salt):
    sys.path[:0] = [str(source), str(kit)]
    os.environ.update(GGA_ROOT=str(kit), GGA_HEADLESS="1", GGA_GAMES="cavebots", GGA_MINUTES=str(seconds/60))
    import practice_notebook

    original = practice_notebook.Observations.record
    previous = deque(maxlen=64)
    kept = {}
    first = None

    def record(witness, log, packet, reply, elapsed_ms):
        nonlocal first
        original(witness, log, packet, reply, elapsed_ms)
        fps = packet["fps"]
        batch = {round(t*fps): bytes(pic) for t,pic in packet["frames"]}
        if first is None:
            previous.extend(batch.items())
            if (reply.get("tool"),reply.get("params")) == ("press_key",{"key":"q"}):
                first = packet["frame"]
                kept.update(previous)
        elif packet["frame"] <= first + 3 * fps:
            kept.update(batch)

    practice_notebook.Observations.record = record
    try:
        args = SimpleNamespace(games="cavebots", minutes=seconds/60, notebook=book, output=output,
                               practice_date=date.fromisoformat(day), practice_seed_salt=salt,
                               hash_frames=True, cave_digs=True, maze_motion=False, reuse_tool_catalog=True)
        practice_notebook.practice(args, kit)
    finally:
        practice_notebook.Observations.record = original
    folder = output/"first-offer"
    folder.mkdir()
    index = {frame:sha256(picture).hexdigest() for frame,picture in sorted(kept.items())}
    with (folder/"pictures.tar.zst").open("xb") as output_file, subprocess.Popen(
            ["zstd","--quiet","-10","--long=25","-c"], stdin=subprocess.PIPE, stdout=output_file) as pack:
        with tarfile.open(fileobj=pack.stdin, mode="w|") as archive:
            for key,picture in {index[frame]:pic for frame,pic in kept.items()}.items():
                entry = tarfile.TarInfo(key+".jpg")
                entry.size = len(picture)
                archive.addfile(entry,BytesIO(picture))
        pack.stdin.close()
        if pack.wait():
            raise RuntimeError("The game-picture archive could not be completed")
    (folder/"frames.json").write_text(json.dumps({"q_frame":first,"pictures":index},indent=2)+"\n")


if __name__ == "__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("source","kit","book","output"):
        cli.add_argument(name,type=lambda v:Path(v).resolve())
    cli.add_argument("seconds",type=int)
    cli.add_argument("day")
    cli.add_argument("salt")
    play(**vars(cli.parse_args()))
