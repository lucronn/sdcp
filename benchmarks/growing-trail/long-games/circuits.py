"""Compare ordinary public practice with the previously selected notebook on the same host."""

import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "unfamiliar-paddle"))
from check_circuits import circuit, compare


def host(name):
    ids = json.loads((HERE / "identity.json").read_bytes())
    control, older = circuit(
        HERE.parent / "circuits" / (name + "-early.tar.xz"), ids["parent"]
    )
    trial, newer = circuit(HERE / (name + "-circuit.tar.xz"), ids["candidate"])
    assert control["served"]["agent"] == trial["served"]["agent"] == ids["agent"]
    assert (
        trial["served"]["growing_trail"] == ids["module"]
        and control["served"]["growing_trail"] == ids["parent_module"]
    )
    assert trial["served"]["paddle"] == control["served"]["paddle"]
    assert all(
        st["seed"] == control["games"][k]["seed"] for k, st in trial["games"].items()
    )
    return dict(control=control, trial=trial, comparison=compare(older, newer))


if __name__ == "__main__":
    print(
        json.dumps({k: host(k) for k in (sys.argv[1:] or ["mac", "linux"])}, indent=2)
    )
