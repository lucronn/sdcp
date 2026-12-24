"""Apply the published practice criteria to the two frozen notebooks and their audited games."""

from argparse import ArgumentParser
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROLES = ("release", "trial")


def read(path):
    return json.loads(path.read_bytes())


def compare_pair(path, notebooks, seconds):
    record = read(path)
    comparison = record["comparison"]
    expected_frames = seconds * 20
    expected_replies = expected_frames // 4 - 1
    scores = {}
    clean = record["complete_clock"] and record["valid_comparison"] and comparison["identical_prefix"]
    for role in ROLES:
        game = comparison[role]
        if notebooks[role] != game["notebook"]:
            raise ValueError(f"Different notebook in {path.name}")
        best = game["best"]
        scores[role] = best["score"] if best else None
        clean = clean and (
            game["game_seconds"] == seconds and game["drawn_game_frames"] == expected_frames
            and game["accepted_replies"] == expected_replies and game["clean_delivery"]
            and game["score_reader_differences"] == 0 and best is not None
        )
    difference = None if None in scores.values() else scores["trial"] - scores["release"]
    return dict(valid=bool(clean), confirmed=scores, difference=difference, evidence=path.name)


def qualify(directory):
    ids = {k: v["notebook"] for k, v in read(directory / "builds.json").items()}
    dates = ("october", "may", "november")
    pairs = {f"{host}-{date}": compare_pair(directory / f"{host}-{date}.json", ids, 120)
             for host in ("mac", "ubuntu") for date in dates}
    for date, seconds in (("august", 120), ("january", 600)):
        pairs["mac-" + date] = compare_pair(directory / f"mac-{date}.json", ids, seconds)

    old = read(directory.parents[1] / "results.json")["pairs"]["paired_january"]
    historical_gain = old["trial"]["best"]["score"] - old["release"]["best"]["score"]
    if not old["valid_comparison"] or historical_gain != old["score_difference"]:
        raise ValueError("Unverified historical January target")
    restored = read(directory / "january-verification.json")
    archive = read(directory / "january-archive.json")
    if restored["compressed_sha256"] != archive["sha256"]:
        raise ValueError("January's restored recording differs from its archive")
    stock = read(directory / "stock-qualification.json")
    package = read(directory / "package.json")
    if stock["notebooks"] != ids or package["notebook"] != ids["trial"]:
        raise ValueError("The package or stock result cites a different participant")

    def gained(pair, threshold):
        return pairs[pair]["valid"] and pairs[pair]["difference"] >= threshold

    checks = {
        "complete_native_pairs": all(pair["valid"] for pair in pairs.values()),
        "october_preserved": all(gained(host + "-october", 0) for host in ("mac", "ubuntu")),
        "august_preserved": gained("mac-august", 0),
        "fresh_date_gain_without_loss": all(
            all(gained(host + "-" + date, 0) for date in ("may", "november"))
            and any(gained(host + "-" + date, 1) for date in ("may", "november"))
            for host in ("mac", "ubuntu")
        ),
        "january_confirmed_gain_reproduced": gained("mac-january", historical_gain),
        "restored_january_scorecard": restored["restored_scorecard_matches"],
        "linux_package_and_four_games": stock["compatible"] and stock["suites"]["trial"] == package["installed_tests"],
    }
    return {"notebooks": ids, "pairs": pairs, "historical_january_gain": historical_gain,
            "checks": checks, "eligible_for_public_practice_handoff": all(checks.values())}


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    result = qualify(HERE)
    if args.check:
        if result != read(HERE / "qualification.json"):
            raise ValueError("Published qualification differs from its scorecards")
    else:
        print(json.dumps(result, indent=2, allow_nan=False))
