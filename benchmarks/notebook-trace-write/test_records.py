"""Replay the original notebook rows and reject corrupt or incomplete evidence."""

import gzip
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from journal import CLOCK_ROW, WORD, FixedJournal, expand, restored

HERE = Path(__file__).resolve().parent


def rejects(raw, frames):
    try:
        restored(raw, frames)
    except ValueError:
        return
    raise AssertionError("Malformed evidence was accepted")


def validate():
    count = 0
    with TemporaryDirectory() as temp:
        for run in range(1, 5):
            prior = HERE.parent / "practice-cpu-share" / f"maze-{run}" / "rpc.json.gz"
            rows = json.loads(gzip.decompress(prior.read_bytes()))["notebook"]
            path = Path(temp) / f"{run}.bin"
            journal = FixedJournal(path)
            for row in rows:
                journal.store(row["frame"], journal.prepare(row))
            frames = [r["frame"] for r in rows]
            raw = path.read_bytes()
            assert restored(raw, frames) == rows
            if run == 1:
                folder = Path(temp) / "published"
                folder.mkdir()
                (folder / "notebook.bin").write_bytes(raw)
                (folder / "gateway.jsonl").write_text(
                    "".join(json.dumps({"frame": f}) + "\n" for f in frames)
                )
                expand(folder)
                expand(folder)
                target = folder / "notebook.jsonl"
                assert [json.loads(line) for line in target.read_bytes().splitlines()] == rows
                target.write_bytes(b"conflicting trace\n")
                try:
                    expand(folder)
                except ValueError:
                    assert target.read_bytes() == b"conflicting trace\n"
                else:
                    raise AssertionError("Conflicting trace was overwritten")
            rejects(raw[:-1], frames)
            rejects(raw, frames[1:])
            rejects(raw, list(reversed(frames)))
            broken = bytearray(raw)
            offset = WORD.size + ((frames[0] // 4) - 1) * (CLOCK_ROW.size + WORD.size)
            WORD.pack_into(broken, offset + CLOCK_ROW.size, 0)
            rejects(broken, frames)
            journal.store(frames[0], journal.prepare(rows[0]))
            rejects(path.read_bytes(), frames)
            journal.slots.raw.close()
            count += len(rows)
        for i, patch in enumerate(
            (
                {"unknown": 1},
                {"frame": 1},
                {"server_enter": [0]},
                {"seconds": float("nan")},
                {"server_return": [0, 0]},
            )
        ):
            path = Path(temp) / f"bad-{i}.bin"
            journal = FixedJournal(path)
            row = dict(rows[0], **patch)
            journal.store(row["frame"], journal.prepare(row))
            rejects(path.read_bytes(), [row["frame"]])
            journal.slots.raw.close()
    assert count == 585
    return count


if __name__ == "__main__":
    print("Verified", validate(), "original timing rows and the rejection cases.")
