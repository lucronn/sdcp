"""Join the saved replies to the real game requests and optionally check the released JPEG archives."""

import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path
import tarfile

HERE = Path(__file__).resolve().parent


def read(path):
    raw = path.read_bytes()
    return json.loads(gzip.decompress(raw) if path.suffix == ".gz" else raw)


def check(archives=None):
    ids = read(HERE.parent / "identity.json")
    manifest = read(HERE / "replay" / "archives.json")
    outputs = {
        (host, role): read(HERE / "replay" / f"{host}-{role}.json.gz")
        for host in ("mac", "linux")
        for role in ("parent", "candidate")
    }
    result = {}
    for archive, spec in manifest.items():
        run = read(HERE / "games" / (spec["run"] + ".json.gz"))
        turns = [row for row in run["turns"] if row["seconds"] <= spec["through_s"]]
        policy = {s["frame"]: s for s in run["policy"]}
        if archives is not None:
            path = archives / archive
            assert sha256(path.read_bytes()).hexdigest() == spec["sha256"]
            with tarfile.open(path, "r|xz") as tape:
                hashes = {}
                for member in tape:
                    if member.name == "turns.json":
                        meta = json.load(tape.extractfile(member))
                    else:
                        digest = sha256(tape.extractfile(member).read()).hexdigest()
                        assert member.name == digest + ".jpg"
                        hashes[digest] = True
                assert (
                    meta["notebook"] == run["ready"] and meta["source"] == run["source"]
                )
                assert hashes.keys() == {row["picture"] for row in meta["samples"]}
                for actual, row in zip(meta["samples"], turns, strict=True):
                    key = row["image_sha256"]
                    assert actual["picture"] == key
                    assert (
                        actual["frame"] == row["frame"]
                        and actual["seconds"] == row["seconds"]
                    )
                    assert actual["receipt"] == row["previous"] and actual[
                        "action"
                    ] == [row["tool"], row["params"]]
                    assert actual["held"] == policy[row["frame"]]["held"]
                    assert (actual["grid"], actual["fps"]) == (
                        row["grid_frames"],
                        row["fps"],
                    )
        result[spec["run"]] = {}
        for role in ("parent", "candidate"):
            mac, linux = [outputs[host, role] for host in ("mac", "linux")]
            assert mac["agent"] == linux["agent"] == ids[role + "_agent"]
            test = mac["openings"][archive]
            assert test == linux["openings"][archive] and test["captured"] == len(turns)
            fork = None
            for i, (frame, answer) in enumerate(test["replies"]):
                row = turns[i]
                assert frame == row["frame"]
                expected = [row["tool"], row["params"]]
                if answer != expected:
                    assert i == len(test["replies"]) - 1
                    fork = dict(
                        frame=frame,
                        seconds=row["seconds"],
                        recorded=expected,
                        replayed=answer,
                    )
            assert test["fork"] == fork
            assert len(test["replies"]) == test["matched"] + int(fork is not None)
            if fork is None:
                assert test["matched"] == len(turns)
            if run["source"] == mac["agent"]:
                assert fork is None
            result[spec["run"]][role] = dict(
                callbacks=len(turns), matched=test["matched"], fork=fork
            )
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archives", type=Path)
    print(json.dumps(check(p.parse_args().archives), indent=2))
