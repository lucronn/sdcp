"""Record each host's active notebook link and check it against the registered criteria."""

import argparse
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def observe(registry, host):
    current = registry / "current.ipynb"
    active = digest(current)
    target = str(current.readlink())
    assert target == f"by-sha256/{active}.ipynb"
    receipt = registry / "qualifications" / active / f"puzzle-finish-{host}.json"
    return {
        "host": host,
        "active_sha256": active,
        "target": target,
        "receipt": read(receipt) if receipt.is_file() else None,
    }


def check():
    proof = HERE / "qualification.json"
    decision = read(proof)
    supported = all(decision["criteria"].values())
    assert supported == decision["selection_supported"]
    assert digest(HERE / "candidate.ipynb") == decision["candidate"]
    expected = decision["candidate"] if supported else decision["parent"]
    hosts = {}
    for host in ("mac", "linux"):
        snapshot = read(HERE / f"{host}-registry.json")
        assert snapshot["host"] == host and snapshot["active_sha256"] == expected
        assert snapshot["target"] == f"by-sha256/{expected}.ipynb"
        if supported:
            receipt = snapshot["receipt"]
            assert receipt["host"] == host and receipt["previous"] == decision["parent"]
            assert (
                receipt["notebook"] == expected
                and receipt["target"] == snapshot["target"]
            )
            assert receipt["qualification_sha256"] == digest(proof)
            assert (
                receipt["qualified_sample_turns"]
                == decision["hosts"][host]["guarded_delivered"]
            )
            assert receipt["project_tests"] == decision["hosts"][host]["tests"]
        hosts[host] = snapshot["active_sha256"]
    return {"candidate_installed": supported, "active_notebooks": hosts}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--observe", type=Path, metavar="REGISTRY")
    parser.add_argument("--host", choices=("mac", "linux"))
    args = parser.parse_args()
    if bool(args.observe) != bool(args.host):
        parser.error("--observe and --host must be supplied together")
    print(
        json.dumps(
            observe(args.observe, args.host) if args.observe else check(), indent=2
        )
    )
