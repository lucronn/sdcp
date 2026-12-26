"""Check the registered diagnostic from both audited four-minute cameras."""
from argparse import ArgumentParser
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def assess(report):
    a, b = (report["players"][role] for role in ("parent", "trial"))
    old, new = (v["recall"] for v in (a, b))
    def fourth(trace):
        return [r for r in trace["entries"] if r["floor"] == 4]
    former, actual = fourth(old), fourth(new)
    taught = [e for e in new["taught"] if e["additional"] and e["floor"] == 4]
    second = actual[1] if len(actual) > 1 else None
    recovered = bool(second and len(former) > 1 and any(
        actual[0]["frame"] < e["frame"] < second["frame"] and e["terrain"] == second["terrain"]
        and e["target"] == second["target"] == 1 for e in taught
    ) and former[1]["terrain"] == second["terrain"] and former[1]["target"] is None)
    fork = report.get("first_different_action")
    evidence = dict(registered_game=report["date"] == "2035-11-20" and report["eligible"]
                    and all(p["game_s"] == 240 and p["matched_actions"] == p["recall"]["matched"] == 1199
                            and p["clean_receipts"] == 1198 for p in (a,b)),
                    recovered_on_second_visit=recovered,
                    common_picture_move=bool(second and fork and fork["same_picture"] and fork["frame"] >= second["frame"]))
    floors = [p["furthest_floor"] for p in (a,b)]
    peaks = [p["pictured_peak"]["score"] for p in (a,b)]
    promotion = dict(verified_recall=all(evidence.values()), reached_fifth_floor=floors[1] >= 5,
                     improved_four_minute_peak=peaks[0] == 32 and peaks[1] > peaks[0])
    return dict(checks=evidence, promotion=promotion, peak=peaks, highest_floor=floors,
                open_qualification_boards=all(promotion.values()))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("score", type=Path)
    args = cli.parse_args()
    print(json.dumps(assess(json.loads(args.score.read_bytes())), indent=2))
