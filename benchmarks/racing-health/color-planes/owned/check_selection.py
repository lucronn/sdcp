"""Verify both active registry receipts against fresh games served through their links."""

from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "unfamiliar-paddle"))
from check_circuits import circuit


def check():
    qualification = HERE / "qualification.json"
    decision = json.loads(qualification.read_bytes())
    assert decision["selection_supported"] and all(decision["criteria"].values())
    parent, candidate = decision["parent"], decision["candidate"]
    assert sha256((HERE / "candidate.ipynb").read_bytes()).hexdigest() == candidate
    hosts = {}
    for host in ("mac", "linux"):
        selected = json.loads((HERE / (host + "-registry.json")).read_bytes())
        receipt = selected["receipt"]
        assert receipt["host"] == host and receipt["previous"] == parent
        assert receipt["notebook"] == selected["active_sha256"] == candidate
        assert receipt["target"] == selected["target"] == f"by-sha256/{candidate}.ipynb"
        assert (
            receipt["qualification_sha256"]
            == sha256(qualification.read_bytes()).hexdigest()
        )
        assert receipt["project_tests"] == decision["hosts"][host]["tests"]
        game, _ = circuit(
            HERE / (host + "-active.tar.xz"),
            candidate,
            {"off_line"},
            6,
            practice_date="2026-12-30",
        )
        result = game["games"]["off_line"]
        assert result["turns"] == 29 and not any(
            result[k] for k in ("errors", "missed", "dropped", "refused")
        )
        assert game["served"]["agent"] == receipt["source"]
        hosts[host] = {
            "active": candidate,
            "turns": result["turns"],
            "displayed": result["outcome"]["points"],
        }
    return hosts


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
