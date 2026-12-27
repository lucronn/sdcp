"""Replay the selected game to the first intercept or the trial to the end."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "early-refill"))
import replay
from camera_stream import check_picture, ledger_entries, read_table


def pictures(name, index, cache, rows):
    """Verify the release object in memory and decode one indexed camera block at a time."""
    if (cache / name).is_file():
        yield from replay.saved_frames(name, index, cache, rows)
        return
    pin = index["files"][name]
    url = f"https://github.com/lucronn/sdcp/releases/download/{pin['release']}/{name}"
    with urlopen(url, timeout=60) as response:
        blob = response.read()
    assert len(blob) == pin["bytes"] and sha256(blob).hexdigest() == pin["sha256"]
    stream = BytesIO(blob)
    table = read_table(stream)
    if not table:
        raise ValueError("An indexed camera is required")
    stream.seek(0)
    entries = iter(ledger_entries(rows, table))
    for packed, length in table:
        raw = subprocess.check_output(["zstd", "-qdc"], input=stream.read(packed))
        if len(raw) != length:
            raise ValueError("Incomplete camera block")
        block = BytesIO(raw)
        while block.tell() < length:
            row, _ = next(entries)
            jpeg = block.read(row["image_bytes"])
            check_picture(jpeg, row)
            yield row, jpeg
    assert next(entries, None) is None


def watch(agent, events):
    original = agent.LastFlower.choose

    def observe(chase, cells, hud, proposed, obs):
        choice = original(chase, cells, hud, proposed, obs)
        if choice:
            pos = cells.index("@")
            dest = pos + agent.CrossingRoutes.OFFSETS[agent.DUNGEON_KEYS.index(choice)]
            assert cells[dest] == "." and chase.expected[0][0] == dest
            events.append(dict(frame=obs.frame, seconds=obs.elapsed_s, jpeg=sha256(obs.image).hexdigest(),
                               position=pos, flower=cells.index("f"), charge=hud["battery"],
                               proposed=proposed, chosen=choice, remaining=list(chase.expected)))
        return choice

    return patch.object(agent.LastFlower, "choose", observe)


if __name__ == "__main__":
    replay.main(__doc__, study=HERE, monitor=watch, prefix=912, camera=pictures)
