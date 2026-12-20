"""Compare ordinary Linux circuits to the same-host frozen parent."""
import json
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
PARENT = HERE.parents[1]
CHECKS = run_path(str(HERE.parents[4] / "maze-flower-on-battery-route/current-notebook/check.py"))


def read(path):
    return json.loads(path.read_bytes())


def circuits():
    parent_id = read(PARENT / "identity.json")["candidate"]
    baseline, _, _ = CHECKS["measured"](PARENT / "linux", "ordinary", parent_id)
    parent_job = read(PARENT / "linux/ordinary.job.json")
    assert parent_job["exit"] == 0
    results = {}
    end = None
    for label, digits in (("two", 2), ("three", 3)):
        folder = HERE / label / "linux"
        book = read(HERE / f"{digits}-id.json")
        assert book["parent"] == parent_id
        job = read(folder / "ordinary.job.json")
        assert job["exit"] == 0 and (end is None or end <= job["start_ns"])
        end = job["end_ns"]
        ids = {"candidate": book["candidate"], "candidate_agent": book["agent_sha256"]}
        result, _ = CHECKS["ordinary_mode"](folder, "ordinary", ids, baseline)
        results[label] = result
    return results


if __name__ == "__main__":
    print(json.dumps(circuits(), indent=2))
