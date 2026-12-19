"""Keep the original deadlines, scores, timings and command associated with each circuit."""

import gzip
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent


def pack(raw, out, four, original):
    slot = raw.name
    job = raw.with_suffix(".job.json")
    assert (
        slot in ("ordinary", "profiled") and json.loads(job.read_bytes())["exit"] == 0
    )
    profiled = slot == "profiled"
    clocks = raw / "notebook" / "agent-timings.jsonl"
    assert clocks.exists() == profiled
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as tmp:
        staging = Path(tmp) / slot
        params = [str(raw), str(staging)]
        if profiled:
            params = [str(four), *params, str(original), str(HERE / "protocol.json")]
        else:
            params = [
                str(original),
                *params,
                "--identities",
                str(HERE / "protocol.json"),
            ]
        subprocess.run([sys.executable, *params], check=True)
        for name in ("practice.json", "gga_run_details.json"):
            (staging / (name + ".gz")).write_bytes(
                gzip.compress((raw / name).read_bytes(), mtime=0)
            )
        if profiled:
            (staging / "agent-timings.jsonl.gz").write_bytes(
                gzip.compress(clocks.read_bytes(), mtime=0)
            )
        (staging / "job.json").write_bytes(job.read_bytes())
        if out.exists():

            def contents(path):
                return {
                    f.relative_to(path): f.read_bytes()
                    for f in path.rglob("*")
                    if f.is_file()
                }

            assert contents(out) == contents(staging)
        else:
            staging.rename(out)


if __name__ == "__main__":
    pack(*(Path(arg).resolve() for arg in sys.argv[1:]))
