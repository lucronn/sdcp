"""Account for missing observations in retained runs excluded from qualification."""

from hashlib import sha256
import json
from pathlib import Path
import tarfile

HERE = Path(__file__).resolve().parent


def observations():
    report = {}
    with tarfile.open(HERE / "incomplete-turns.tar.xz") as bundle:
        for member in bundle:
            tag = Path(member.name).stem
            data = bundle.extractfile(member).read()
            # An interrupted process can leave one unterminated record at the end.
            rows = [
                json.loads(line)
                for line in data.splitlines(keepends=True)
                if line.endswith(b"\n")
            ]
            frames = [r["frame"] for r in rows]
            assert frames == sorted(set(frames)) and all(f % 4 == 0 for f in frames)
            missing = sorted(set(range(4, frames[-1] + 1, 4)).difference(frames))
            report[tag] = dict(
                observations=len(rows),
                last_frame=frames[-1],
                last_seconds=frames[-1] / 20,
                missing_frames=missing,
                turn_log_sha256=sha256(data).hexdigest(),
            )
    return report


if __name__ == "__main__":
    observed = observations()
    assert observed == json.loads((HERE / "incomplete.json").read_bytes())
    print(
        "Verified",
        len(observed),
        "excluded runs against their original observation logs.",
    )
