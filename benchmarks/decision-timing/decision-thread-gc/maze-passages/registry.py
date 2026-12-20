"""Read the notebook registry link, or use the existing installer after qualification."""

import argparse
import json
import runpy
from hashlib import sha256
from pathlib import Path


def observe(registry, host):
    pointer = registry / "current.ipynb"
    active = sha256(pointer.read_bytes()).hexdigest()
    target = str(pointer.readlink())
    assert target == f"by-sha256/{active}.ipynb"
    receipt = registry / "qualifications" / active / f"maze-passages-{host}.json"
    return dict(
        host=host,
        active_sha256=active,
        target=target,
        receipt=json.loads(receipt.read_bytes()) if receipt.is_file() else None,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("host", choices=("mac", "linux"))
    p.add_argument("project", type=Path)
    p.add_argument("--selector", type=Path)
    p.add_argument("--study", type=Path)
    p.add_argument("--proof", type=Path)
    p.add_argument("--install", action="store_true")
    a = p.parse_args()
    if a.selector:
        assert a.study and a.proof
        value = runpy.run_path(str(a.selector))["register"](
            a.project,
            a.study / "candidate.ipynb",
            a.study / "project",
            a.study / (a.host + "-july"),
            a.proof,
            a.host,
            not a.install,
            identity_file="identity.json",
            stage_file="builds.json",
            module="grid_routes.py",
            receipt_prefix="maze-passages",
        )
    else:
        assert not a.install
        value = observe(a.project / "runs/verified-notebooks", a.host)
    print(json.dumps(value, indent=2))
