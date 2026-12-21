"""Retain the notebook binding, original practice receipts and per-turn inputs."""

import argparse
import ctypes
from hashlib import sha256
import gzip
import json
from pathlib import Path


def retain(case, target):
    def read(path):
        return json.loads(path.read_bytes())

    receipt = read(case / "practice.json")
    binding = read(case / "notebook/listening.json")
    assert binding["notebook_sha256"] == receipt["notebook_sha256"]
    source = {}
    for name in ("agent.py", "mask_windows.py", "mask_windows_v1.so"):
        source[name] = sha256((case / "notebook" / name).read_bytes()).hexdigest()
    assert source["agent.py"] == receipt["source_sha256"]
    lib = ctypes.CDLL(str((case / "notebook/mask_windows_v1.so").resolve()))
    read_centers = lib.sdcp_shield_centers_v1
    read_centers.argtypes = (ctypes.c_char_p,) * 4 + (
        ctypes.c_size_t,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.POINTER(ctypes.c_int32),
        ctypes.c_int,
    )
    read_centers.restype = ctypes.c_int
    square = bytes([255]) * 4
    center = (ctypes.c_int32 * 2)(-1, -1)
    assert read_centers(
        square, square, square, square, 4, 2, 2, center, 1
    ) == 1 and tuple(center) == (0, 0)
    source["shield_reader_symbol"] = "sdcp_shield_centers_v1"
    games = {}
    for episode in receipt["episodes"]:
        game = episode["game"]
        raw = (case / "games" / game / "turns.jsonl").read_text().splitlines()
        turns = []
        for line in raw:
            row = json.loads(line)
            turn = {
                k: row[k]
                for k in (
                    "seconds",
                    "frame",
                    "tool",
                    "params",
                    "image_sha256",
                    "image_bytes",
                )
            }
            turn["previous"] = {
                k: row["previous"].get(k) for k in ("ok", "error", "dropped")
            }
            turns.append(turn)
        games[game] = turns
    data = dict(
        receipt=receipt,
        served=binding["notebook_sha256"],
        source=source,
        official=read(case / "gga_run_details.json"),
        turns=games,
    )
    target.write_bytes(
        gzip.compress(json.dumps(data, separators=(",", ":")).encode(), mtime=0)
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    retain(args.case, args.output)
