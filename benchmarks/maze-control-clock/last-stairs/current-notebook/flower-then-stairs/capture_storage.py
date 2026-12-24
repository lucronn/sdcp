"""Re-record every delivered November decision JPEG and compare independent versus shared file blocks."""

from argparse import ArgumentParser
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parents[3] / "flight-closing/stock-clock")]
from capture import save_picture
from pack_pair import digest, RECEIPTS


def read(path):
    return json.loads(path.read_bytes())


def replay_storage(archive, stages):
    entry = read(HERE.parent / "archives.json")[archive.name]
    assert archive.name == "mac-first-november.tar.zst" and digest(archive) == entry["sha256"]
    with TemporaryDirectory() as directory:
        work = Path(directory)
        original = work / "original"
        original.mkdir()
        subprocess.run(["tar", "--zstd", "-xf", archive, "-C", original], check=True)
        released = original / "november-released"
        trial = original / "november-trial"
        paired = work / "paired"
        paired.mkdir()
        (paired / released.name).symlink_to(released, target_is_directory=True)
        replacement = paired / trial.name
        replacement.mkdir()
        for name in RECEIPTS:
            (replacement / name).hardlink_to(trial / name)
        receives = [json.loads(row)["image_sha256"] for row in (trial / "turns.jsonl").read_bytes().splitlines()]
        final = [key for _, key in read(trial / "last-pair.json")]
        baseline = released / "decision-pictures"
        plain = work / "independent-pictures"
        shared = replacement / "decision-pictures"
        for key in receives + final:
            jpeg = (trial / "decision-pictures" / (key + ".jpg")).read_bytes()
            assert save_picture(plain, jpeg) == save_picture(shared, jpeg, baseline) == key
        expected = {key + ".jpg" for key in receives + final}
        assert {p.name for p in plain.iterdir()} == {p.name for p in shared.iterdir()} == expected

        common = independent_bytes = added_bytes = plain_blocks = added_blocks = 0
        for name in expected:
            encoded = shared / name
            separate = plain / name
            reference = baseline / name
            assert digest(encoded) == digest(separate) == encoded.stem
            independently_stored = separate.stat()
            independent_bytes += independently_stored.st_size
            plain_blocks += independently_stored.st_blocks * 512
            if reference.exists():
                assert encoded.samefile(reference) and not separate.samefile(reference)
                common += 1
            else:
                added_bytes += encoded.stat().st_size
                added_blocks += encoded.stat().st_blocks * 512
        subprocess.run([sys.executable, HERE.parent / "audit_pair.py", stages, paired, "november",
                        HERE.parent / "mac-november.json", "--check"], check=True)
    return {"archive": archive.name, "archive_sha256": entry["sha256"], "decisions": len(receives),
            "final_frames": len(final), "distinct_trial_pictures": len(expected), "shared_with_control": common,
            "new_pictures": len(expected) - common, "independent_picture_bytes": independent_bytes,
            "additional_picture_bytes": added_bytes, "independent_allocated_file_bytes": plain_blocks,
            "additional_allocated_file_bytes": added_blocks, "score_audit_reproduced": True}


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("stages", type=Path)
    p.add_argument("--write", action="store_true")
    a = p.parse_args()
    record = replay_storage(a.archive.resolve(), a.stages.resolve())
    result = HERE / "capture-storage.json"
    if a.write:
        result.write_text(json.dumps(record, indent=2) + "\n")
    else:
        previous = read(result)
        for key in record.keys() - {"independent_allocated_file_bytes", "additional_allocated_file_bytes"}:
            assert record[key] == previous[key]
    print(json.dumps(record))
