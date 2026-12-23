"""Check all four stock Mac openings against the selected driver's original circuit."""

from argparse import ArgumentParser
from pathlib import Path
import json
import sys
from experiment import HEALTH, HERE, read

sys.path.insert(0, str(HEALTH / "after-result-card/fresh-roads"))
from stock import mac_circuit

if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("recordings", type=Path)
    p.add_argument("--check", action="store_true")
    a = p.parse_args()
    ids = read(HERE / "builds.json")
    data = mac_circuit(
        a.recordings.resolve(),
        {"release": ids["selected-target"], "trial": ids["camera-target"]},
    )
    dest = HERE / "mac-openings.json"
    if a.check:
        assert data == read(dest)
    else:
        dest.write_text(json.dumps(data, indent=2) + "\n")
    print({k: [v["controls"], v["decision_pictures"]] for k, v in data.items()})
