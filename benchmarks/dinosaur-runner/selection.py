"""Apply the registered release checks to the published results."""

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def decide():
    short = json.loads((HERE / "results.json").read_bytes())
    landing = json.loads((HERE / "landing-results.json").read_bytes())
    baseline = json.loads((HERE / "protocol.json").read_bytes())["notebook"]
    variant = json.loads((HERE / "landing.json").read_bytes())["notebook"]
    cleared = landing["both_passed_failure_course"]
    transferred = landing.get("both_passed_transfer", False)
    ordinary = None
    if cleared and transferred:
        from ordinary_selection import qualification

        ordinary = qualification()
        assert ordinary == json.loads((HERE / "qualification.json").read_bytes())
    promote = bool(ordinary and ordinary["selection_supported"])
    return dict(
        short_hold_passed=short["external_checks_passed"],
        landing_cleared_original_failure=cleared,
        landing_passed_transfer=transferred,
        public_qualification=ordinary["criteria"] if ordinary else None,
        promoted=promote,
        selected=variant if promote else baseline,
    )


if __name__ == "__main__":
    print(json.dumps(decide(), indent=2))
