"""Reconcile the board option with the organizer, all opening pictures and both repeat runs."""

from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import zlib

import polars as pl

HERE = Path(__file__).resolve().parent
PADDLE = HERE.parents[3] / "unfamiliar-paddle"
sys.path.insert(0, str(PADDLE))
from check_external import contents
from pack import pack


def collect(run, archive):
    opening = sorted(
        p.relative_to(run).as_posix() for p in (run / "opening").glob("*.jpg")
    )
    assert len(opening) == 29
    pack(run, archive, extra_files=opening)


def validate(folder=HERE):
    notebook = json.loads((HERE.parent / "identity.json").read_bytes())["previous"]
    result = {}
    for host in ("mac", "linux"):
        records = {}
        photos = {}
        for case in ("a", "b", "again"):
            files = contents(folder / f"{host}-{case}.tar.xz")
            captured = json.loads(files["practice.json"])
            (game,) = json.loads(files["gga_run_details.json"])["per_game_results"]
            turns = list(map(json.loads, files["turns.jsonl"].splitlines()))
            salt = "sdcp-practice-cli-" + ("b" if case == "b" else "a")
            seed = zlib.crc32(f"{salt}:field_turns".encode()) & 0xFFFFFFFF
            assert captured["game"] == game["game_id"] == "field_turns"
            assert (
                captured["practice_date"] == "2026-12-26"
                and captured["practice_seed_salt"] == salt
            )
            assert captured["seed"] == game["seed"] == seed
            assert (
                captured["notebook_sha256"]
                == json.loads(files["served.json"])["notebook"]
                == notebook
            )
            assert pl.read_parquet(BytesIO(files["submission.parquet"])).to_dicts() == [
                captured["gateway_row"]
            ]
            assert (
                game["status"] == "ok" and game["elapsed_s"] == captured["game_s"] == 6
            )
            assert len(turns) == captured["steps"] == game["steps"] == 29
            assert not any(captured[k] for k in ("refused", "dropped", "agent_errors"))
            assert all(
                game["cadence_stats"][k] == 0
                for k in ("refused", "dropped", "replaced")
            )
            pics = []
            for i, t in enumerate(turns, 1):
                assert t["frame"] == i * 4
                image = files[f"opening/{i*4:05}.jpg"]
                assert sha256(image).hexdigest() == t["image_sha256"]
                pics.append(t["image_sha256"])
            records[case] = {
                "salt": salt,
                "seed": seed,
                "turns": len(pics),
                "opening": pics[0],
            }
            photos[case] = pics
        assert photos["again"] == photos["a"]
        different = [
            4 * i
            for i, (a, b) in enumerate(zip(photos["a"], photos["b"], strict=True), 1)
            if a != b
        ]
        assert different
        result[host] = dict(
            runs=records,
            identical_repeated_frames=len(photos["a"]),
            first_different_picture=different[0],
            different_frames=len(different),
        )
    return result


if __name__ == "__main__":
    if len(sys.argv) == 3:
        collect(Path(sys.argv[1]), Path(sys.argv[2]))
    else:
        print(json.dumps(validate(), indent=2))
