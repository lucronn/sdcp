"""Apply the published last-charge qualification criteria to the independently checked clocks."""

from argparse import ArgumentParser
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent


def read(f):
    return json.loads(f.read_bytes())


def qualify(evidence, entry):
    cases = read(HERE / "study.json")["days"]
    reports = {case: read(evidence / (case + ".json")) for case in (*cases, "stock")}
    pairs = {case: reports[case]["measurement"] for case in cases}
    diagnostic = pairs["diagnostic"]
    fork = diagnostic["first_different_action"]
    witness = next(
        (
            event
            for event in diagnostic["changes"]
            if fork
            and fork["same_picture"]
            and event["picture"]["frame"] == fork["frame"]
            and event["picture"]["hud"]["battery"] == 1
            and event["status"] == "pictured pickup"
        ),
        None,
    )
    prior = pairs["prior"]["players"]
    stock = reports["stock"]["measurement"]
    criteria = dict(
        four_complete_matched_clocks=all(p["eligible"] for p in pairs.values()),
        confirmed_last_charge_pickup=bool(witness),
        higher_diagnostic_peak=diagnostic["trial_minus_previous"] > 0,
        retained_prior_peak=prior["parent"]["pictured_peak"]["score"] == 1392
        and pairs["prior"]["trial_minus_previous"] >= 0,
        nov16_no_loss=pairs["nov16"]["trial_minus_previous"] >= 0,
        nov17_no_loss=pairs["nov17"]["trial_minus_previous"] >= 0,
        stock_roster_and_saves=stock["passed"]
        and set(stock["save_layouts"]) == {"flat", "nested"},
    )
    pin = read(HERE / "candidate.json")
    installed = read(entry)
    ordinary = (
        installed["notebook"] == pin["notebook"]
        and installed["release"] == pin["release"]
        and installed["seconds"] == 200
        and installed["matched_actions"] == 999
        and installed["peak"] == 192
    )
    return dict(
        gameplay_qualified=all(criteria.values()),
        ordinary_entry_verified=ordinary,
        eligible_for_selection=all(criteria.values()) and ordinary,
        criteria=criteria,
        pairs=pairs,
        ordinary_entry=installed,
        stock=stock,
    )


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("evidence", "entry", "output"):
        cli.add_argument(name, type=Path)
    a = cli.parse_args()
    a.output.write_text(
        json.dumps(qualify(a.evidence.resolve(), a.entry.resolve()), indent=2) + "\n"
    )
