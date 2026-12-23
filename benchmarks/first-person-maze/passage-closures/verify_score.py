"""Cross-check a native archive and its photographed result with the Linux OCR reader."""
from argparse import ArgumentParser
import json
from pathlib import Path

from inspect_game import HERE, read, score


def verify(original, course, run, pairs=None):
    if pairs is not None:
        matches = [row for row in read(pairs).values() if row["course"] == course
                   and any(row.get(key, "").endswith("/" + run) for key in ("run", "control_run"))]
        if len(matches) != 1:
            raise ValueError("Expected one published pair for this original run and course")
        report = matches[0]
    elif course == "n":
        report = read(HERE / "september.json")
    else:
        name = {"a":"December", "b":"February", "c":"April", "k":"May", "m":"July"}[course]
        report = read(HERE / "outcomes.json")[name]
    role = "baseline" if report.get("control_run", "").endswith("/" + run) else "trial"
    prefix = "control_" if role == "baseline" else ""
    route = read(original / "verified-route.json")
    if (report[prefix + "run"].rsplit("/", 1)[-1] != run or report[prefix + "sha256"] != route["archive_sha256"]
            or report[role]["notebook"] != route["notebook"]
            or report[role]["decisions"] != route["matching_decisions"]):
        raise ValueError("The original game archive or route differs from the published measurement")
    actual, _, _ = score(original / "cameras" / course, HERE / "read_card_tesseract.py")
    expected = report[role].copy()
    expected_card = expected.pop("card").copy()
    actual_card = actual.pop("card")
    # Different OCR engines may space the replay prompt differently.
    lines = actual_card.pop("printed_lines")
    expected_card.pop("printed_lines")
    if actual != expected or actual_card != expected_card:
        raise ValueError(f"Independent organizer or finish verification differs: {actual_card}")
    return {"archive_sha256":route["archive_sha256"], "matching_decisions":route["matching_decisions"],
            "printed_lines":lines, "verified_finish":actual_card["verified_finish"],
            "printed_time":actual_card.get("printed_time"), "decisions":actual["decisions"],
            "accepted":actual["accepted"], "controls_after_card":actual["controls_after_card"]}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("original",type=Path)
    cli.add_argument("course",choices=("a","b","c","k","m","n","o"))
    cli.add_argument("run")
    cli.add_argument("--pairs", type=Path, help="Paired clocks published by another registered study")
    args = cli.parse_args()
    result = verify(args.original, args.course, args.run, args.pairs)
    (args.original / "verified-score.json").write_text(json.dumps(result, indent=2)+"\n")
    print(json.dumps(result))
