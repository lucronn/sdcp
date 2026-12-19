"""Compare the full printed-generator fallback with its frozen stroke-only parent."""

import argparse
import json
from pathlib import Path
from runpy import run_path

from games import FULL, HERE, base


def verify(assets):
    folder = HERE / "generator"
    identity = HERE / "generator-identity.json"
    ids = json.loads(identity.read_bytes())
    parent = base["read"](HERE / "games/mac-march.json.gz")
    trial = base["read"](folder / "games/mac-generator.json.gz")
    assert ids["control"] == parent["ready"]
    assert ids["candidate"] == trial["ready"] and ids["agent"] == trial["source"]
    assert trial["observer"] == parent["observer"]
    assert parent["practice"]["minutes"] == trial["practice"]["minutes"] == 1
    details = run_path(str(FULL / "offers.py"))["check"](
        "mac-generator",
        assets,
        study=folder,
        identity=identity,
        expected_date="2026-03-11",
    )
    comparison = base["comparison"](parent, trial)
    first = comparison["first_changed_action"]
    assert first["same_picture"]
    offer = next(o for o in details["orders"] if o["frame"] == first["frame"])
    assert offer["short_reader"] is None and offer["full_generator"]
    debit = next((p for p in details["payments"] if p["offer"] == first["frame"]), None)
    return dict(
        comparison=comparison, first_offer=offer, first_payment=debit, trial=details
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=Path)
    print(json.dumps(verify(parser.parse_args().assets), indent=2))
