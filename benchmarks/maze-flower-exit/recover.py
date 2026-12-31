"""Recover the organizer's one automatic retry from a two-episode camera."""

from argparse import ArgumentParser
import gzip
from hashlib import file_digest
import json
from pathlib import Path
from runpy import run_path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory


def digest(path):
    with path.open("rb") as source:
        return file_digest(source, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def ledger(path):
    return list(map(json.loads, path.read_bytes().splitlines()))


def verify_prefix(bench, first, retry):
    accepted = run_path(str(bench / "round-entry/stock-flight/score.py"))["accepted"]
    assert 0 < len(first) < len(retry) == 1199
    assert first[0]["previous"] == retry[0]["previous"] == {}
    for index, row in enumerate(first):
        assert row["frame"] == (index + 1) * 4 and row["seconds"] == row["frame"] / 20
        assert all(row[key] == retry[index][key] for key in ("frame", "image_sha256", "image_bytes", "tool", "params"))
        assert "agent_error" not in row
        if index:
            assert accepted(first[index - 1], row)


def extract(source, target, first, retry):
    from camera_seek import BLOCK_BYTES, CameraBlocks, read_table
    from camera_stream import frames, verify

    # The interrupted attempt is an exact prefix of the retry. Retain whole blocks
    # from that prefix and encode the retry's remaining JPEGs, checking both episodes.
    with source.open("rb") as original:
        table = read_table(original)
    assert table
    keep, offset = [], 0
    first_bytes = sum(row["image_bytes"] for row in first)
    for compressed, raw in table:
        if offset + raw > first_bytes:
            break
        keep.append((compressed, raw))
        offset += raw
    if sys.platform == "darwin":
        subprocess.run(["cp", "-c", source, target], check=True)
    else:
        shutil.copyfile(source, target)
    with target.open("r+b") as output:
        output.seek(sum(length for length, _ in keep))
        output.truncate()
        writer = CameraBlocks(output, BLOCK_BYTES)
        writer.sizes.extend(keep)
        # Continuous indices are used only by the compressed stream reader.
        # Both original frame clocks stay in their respective ledgers.
        combined = first + [dict(row, frame=row["frame"] + first[-1]["frame"]) for row in retry]
        for i, (_, jpeg) in enumerate(frames(source, combined)):
            if i < len(first):
                continue
            if offset:
                offset -= len(jpeg)
                assert offset >= 0
            else:
                writer.write(jpeg)
        assert not offset
        writer.finish()
    return verify(target, target.parent / "turns.jsonl")


def recover(bench, run, destination):
    assert not destination.exists()
    sys.path.insert(0, str(bench / "maze-flower-approach/shared-arrow/ten-minutes"))
    source = run.with_suffix(".zst.part")
    first = ledger(run / "turns.jsonl")
    retry = ledger(run / "retry/turns.jsonl")
    verify_prefix(bench, first, retry)
    native, = read(run / "gga_run_details.json")["per_game_results"]
    practice = read(run / "practice.json")
    assert native["first_attempt"]["status"] != "ok" and native["status"] == "ok"
    assert not native.get("crashed_twice") and native["steps"] == len(retry)
    assert practice == read(run / "retry/practice.json") and practice["evidence_directory"] == "retry"
    with TemporaryDirectory(dir=destination.parent) as temp:
        target = Path(temp) / "recovered"
        if sys.platform == "darwin":
            subprocess.run(["cp", "-cR", run / "retry", target], check=True)
        else:
            shutil.copytree(run / "retry", target)
        shutil.copytree(run / "notebook", target / "notebook")
        for name in ("gga_run_details.json", "submission.parquet"):
            shutil.copyfile(run / name, target / name)
        camera = extract(source, target / "decisions.zst", first, retry)
        (target / "camera.json").write_text(json.dumps(camera, indent=2) + "\n")
        evidence = dict(first=len(first), last_frame=first[-1]["frame"], retry=len(retry),
                        interrupted=digest(run / "turns.jsonl"), complete=digest(target / "turns.jsonl"),
                        combined=digest(source), extracted=digest(target / "decisions.zst"),
                        native=digest(target / "gga_run_details.json"))
        (target / "interrupted.json").write_text(json.dumps(evidence, indent=2) + "\n")
        with (target / "interrupted.jsonl.gz").open("xb") as out:
            out.write(gzip.compress((run / "turns.jsonl").read_bytes(), mtime=0))
        target.rename(destination)
    return evidence


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for arg in ("bench", "run", "destination"):
        parser.add_argument(arg, type=lambda p: Path(p).resolve())
    assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode
    print(json.dumps(recover(**vars(parser.parse_args())), indent=2))
