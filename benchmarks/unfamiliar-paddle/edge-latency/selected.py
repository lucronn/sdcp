"""Select the qualified notebook or check the game subsequently served through its link."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys


def install(project, candidate, staged, circuit, proof, host, preview=False):
    from select_notebook import register
    receipt = register(project, candidate, staged, circuit, proof, host, preview,
                       identity_file="identity.json", stage_file="identity.json",
                       receipt_prefix="paddle-edge-latency")
    link = project / "runs/verified-notebooks/current.ipynb"
    return {"receipt": receipt, "current": sha256(link.read_bytes()).hexdigest(),
            "target": str(link.readlink())}


def check_selection(proof):
    from check import mouse
    decision = json.loads((proof / "qualification.json").read_bytes())
    parent, candidate = decision["parent"], decision["candidate"]
    target = "by-sha256/" + candidate + ".ipynb"
    qualification = sha256((proof / "qualification.json").read_bytes()).hexdigest()
    summary = {}
    for host in ("mac", "linux"):
        folder = proof / host
        selected = json.loads((folder / "registry.json").read_bytes())
        receipt = selected["receipt"]
        assert receipt["previous"] == parent and receipt["notebook"] == selected["current"] == candidate
        assert receipt["host"] == host and receipt["target"] == selected["target"] == target
        assert receipt["qualification_sha256"] == qualification and receipt["qualified_sample_turns"] == 596
        confirmed = mouse(host, folder / "selected.tar.xz")
        assert confirmed["passed"] and confirmed["candidate"] == candidate
        summary[host] = {"current": candidate, "target": target, "moves": confirmed["tools"]["move"],
                         "pictures": confirmed["pictures"], "turns": confirmed["turns"],
                         "returns_s": confirmed["returns_s"], "clears_s": confirmed["clears_s"],
                         "relay": confirmed["relay"]["candidate"]}
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("check", "preview", "install"))
    parser.add_argument("--proof", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--registry-helper", type=Path)
    for arg in ("project", "candidate", "staged", "circuit"):
        parser.add_argument("--" + arg, type=Path)
    parser.add_argument("--host", choices=("mac", "linux"))
    args = parser.parse_args()
    sys.path.insert(0, str(args.registry_helper or args.proof.parent))
    if args.command == "check":
        result = check_selection(args.proof)
    else:
        result = install(args.project, args.candidate, args.staged, args.circuit, args.proof,
                         args.host, args.command == "preview")
    print(json.dumps(result, indent=2))
