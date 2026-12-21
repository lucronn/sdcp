"""Verify the attempted pairs, photographed outcomes, notebook identities and clocks."""

import argparse
import gzip
import json
import re
import sys
from hashlib import file_digest
from pathlib import Path

from mismatches import audit

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from verify import circuit, game, read


def check_attempts(folder, layout, events):
    obs = read(folder / "observations.json")
    points = [(x, y) for y in layout["ys"] for x in layout["xs"]]
    moves = []
    for click in obs["clicks"]:
        x, y = click["point"]
        cells = [
            i
            for i, (cx, cy) in enumerate(points)
            if abs(cx - x) <= 6 and abs(cy - y) <= 6
        ]
        if cells:
            (i,) = cells
            moves.append((click["frame"], i, click["acknowledged"]))
    assert len(moves) // 2 == len(events)
    rejected = set()
    for n, row in enumerate(events):
        (a, i, accepted_a), (b, j, accepted_b) = moves[2 * n : 2 * n + 2]
        assert i != j and [a, b] == row["requests"] and [i, j] == row["cells"]
        assert [accepted_a, accepted_b] == row["acknowledged"]
        pair = tuple(sorted((i, j)))
        assert (pair in rejected) == row["repeated_known_mismatch"]
        opened, covered = row["both_exposed"], row["both_covered_again"]
        last = moves[2 * n + 2][0] if 2 * n + 2 < len(moves) else 1196
        if opened is not None:
            assert accepted_a and accepted_b and b < opened <= last
        if covered is not None:
            assert opened is not None and opened < covered <= last
            rejected.add(pair)
    last_click = next(reversed(obs["clicks"]), {})
    last_frame = last_click.get("frame", -1)
    return {
        "two_card_requests": len(events),
        "last_click_s": last_click.get("seconds"),
        "later_turns_without_a_click": sum(
            json.loads(line)["frame"] > last_frame
            for line in gzip.decompress(
                (folder / "turns.jsonl.gz").read_bytes()
            ).splitlines()
        ),
        "pictured_rejections": sum(r["both_covered_again"] is not None for r in events),
        "distinct_rejected_pairs": len(rejected),
        "repeated_known_mismatches": sum(r["repeated_known_mismatch"] for r in events),
    }


def report(archives=None):
    identity = read(HERE / "identity.json")
    layouts = read(HERE.parent / "review.json")
    reviews = read(HERE / "review.json")
    games = {}
    for name, case in reviews.items():
        layout = layouts[case["board"] + "-trial"]["layout"]
        folder = (HERE / case.get("folder", name)).resolve()
        review = {"layout": layout, "visible_pairs": case["visible_pairs"]}
        result = game(folder.name, review, identity[case["player"]], folder.parent)
        event_file = (
            (HERE / case["mismatches"])
            if "mismatches" in case
            else folder / "mismatches.json"
        )
        events = read(event_file)
        receipt = read(folder / "observations.json")
        assert receipt["salt"] == case["salt"]
        if archives:
            info = receipt["original"]
            archive = archives / info["archive"]
            with archive.open("rb") as f:
                assert file_digest(f, "sha256").hexdigest() == info["sha256"]
            assert audit(archive, layout) == events
        games[name] = result | check_attempts(folder, layout, events)
    for comparison in [
        ["known-first", "emoji-diagnosis", "emoji-alignment", "known-emoji"],
        ["fresh-emoji-first", "fresh-emoji-repair"],
    ]:
        assert len({(games[k]["seed"], games[k]["opening"]) for k in comparison}) == 1
    assert games["fresh-emoji-repair"]["seed"] != games["known-emoji"]["seed"]
    assert (
        games["fresh-fruit-repair"]["seed"]
        != read(HERE.parent / "fruit-trial/observations.json")["seed"]
    )
    roster = circuit(identity, HERE)
    suite = (HERE / "source-tests.txt").read_text()
    count = int(re.search(r"Ran (\d+) tests", suite)[1])
    repair = ["known-emoji", "fresh-emoji-repair", "fresh-fruit-repair"]
    for name in repair:
        result = games[name]
        result["all_attempts_explained"] = (
            result["two_card_requests"]
            == result["visible_pairs"] + result["pictured_rejections"]
        )
    criteria = {
        "all_three_boards_finished": all(games[k]["complete"] for k in repair),
        "same_or_more_pairs_on_fresh_emoji": games["fresh-emoji-repair"][
            "visible_pairs"
        ]
        >= games["fresh-emoji-first"]["visible_pairs"],
        "no_repeated_witnessed_mismatch": all(
            games[k]["repeated_known_mismatches"] == 0
            and games[k]["all_attempts_explained"]
            for k in repair
        ),
        "clean_clocks_and_exact_replays": all(
            g["clean_clock"] and g["replies"] == 299 for g in games.values()
        ),
        "source_tests": count == 428 and suite.rstrip().endswith("OK"),
        "public_games": all(
            g["clean"]
            and g["all_turns"]
            and g["same_pictures"] == g["same_controls"] == 149
            for g in roster.values()
        ),
    }
    return {
        "games": games,
        "public_games": roster,
        "source_tests": count,
        "criteria": criteria,
        "qualifies_for_selection": all(criteria.values()),
        "installed": identity["baseline"],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--archives",
        type=Path,
        help="Recompute face and back evidence from every original JPEG archive",
    )
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    result = report(args.archives)
    if args.check:
        assert result == read(HERE / "results.json")
    print(json.dumps(result, indent=2))
