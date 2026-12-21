"""Reconstruct the five dated games, the rebuilt repeat and all four regular scorecards."""
import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
DAYS = {"december": ("2026-12-11", 1261), "september": ("2026-09-14", 957),
        "june": ("2026-06-08", 1911), "later-december": ("2026-12-21", 1566),
        "october": ("2026-10-03", 700)}


def verify(study, output, source):
    from live_december import measure, paths
    fresh = measure(study, source, output)
    assert fresh == json.loads((output / "fresh-december.json").read_bytes())
    prior = paths(study)
    sys.path.insert(0, str(source))
    from bundles import restore
    from score import compare, read, score
    from regular import circuit
    from video import geometry, verify_score_frame

    ids = read(study / "identity.json")
    candidate = ids["rebuilt.ipynb"]["sha256"]
    neighbor = prior / "supply-shortage"
    games, comparisons, gates = {}, {}, {}
    with TemporaryDirectory() as temp:
        root = Path(temp)
        for game, (date, minimum) in DAYS.items():
            base = prior / "october-control.tar.xz" if game == "october" else prior.parent / (game + ".tar.xz")
            a, b = root / (game + "-parent"), root / game
            restore(neighbor / (game + ".tar.xz"), a, base)
            restore(output / (game + ".tar.xz"), b, base)
            previous, old = score(a, ids["parent"], date, 600)
            revised, new = score(b, candidate, date, 600)
            receipt = read(b / "practice.json")
            assert read(a / "practice.json")["seed"] == receipt["seed"]
            assert receipt["decision_grid"]["unobserved_points"] == 0
            peak = max((r["peak"] for r in receipt["maze_attempts"] if r["peak"]), key=lambda r: r["score"])
            games[game] = dict(parent=previous, candidate=revised, threshold=minimum, peak=peak)
            comparisons[game] = compare(old, new)
            gates[game] = revised["best_score"] >= minimum
            if game == "september":
                gates[game] = gates[game] and revised["highest_confirmed_floor"] >= 8
            if game == "december":
                assert fresh["candidate"] == revised and fresh["parent"] == previous
                gates[game] = gates[game] and fresh["qualified"]
                repeat = root / "repeat"
                restore(output / "repeat.tar.xz", repeat)
                short_score, short = score(repeat, candidate, date, 390)
                repeat_receipt = read(repeat / "practice.json")
                assert repeat_receipt["seed"] == receipt["seed"] and repeat_receipt["decision_grid"]["unobserved_points"] == 0
                cm = compare(new, short)
                landmark = fresh["arrival"]
                gates["repeat"] = bool(landmark and cm["matching_prefix"] >= landmark["frame"] // 4
                                       and short_score["best_score"] > previous["best_score"])
                comparisons["repeat"] = dict(comparison=cm, candidate=short_score)
                film = output / "rebuilt-repeat.mp4"
                assert geometry(film) == (960, 600, len(short), "5/1")
                with (output / "rebuilt-repeat.jsonl").open() as log:
                    assert list(map(json.loads, log)) == [[r["frame"],r["seconds"]] for r in short]
                high = max((r["peak"] for r in repeat_receipt["maze_attempts"] if r["peak"]), key=lambda r: r["score"])
                verify_score_frame(film, high, (repeat / high["image"]).read_bytes())
    baseline = circuit(neighbor / "regular.tar.xz", ids["parent"])
    current = circuit(output / "regular.tar.xz", candidate)
    regular = {}
    for game, (old, card, gateway, seed) in baseline.items():
        new, outcome, result, new_seed = current[game]
        pair = compare(old, new)
        regular[game] = dict(comparison=pair, previous=card["value"], candidate=outcome["value"],
                             qualified=seed==new_seed and card==outcome and gateway==result and pair["matching_prefix"]==149)
    gates["regular"] = all(r["qualified"] for r in regular.values())
    return dict(games=games, comparisons=comparisons, regular=regular, gates=gates, qualified=all(gates.values()))


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source",type=Path,required=True)
    parser.add_argument("--study",type=Path,default=HERE)
    parser.add_argument("--output",type=Path,default=HERE)
    parser.add_argument("--write",action="store_true")
    args=parser.parse_args()
    report=verify(args.study.resolve(),args.output.resolve(),args.source.resolve())
    saved=args.output/"cohort.json"
    if args.write:saved.write_text(json.dumps(report,indent=2)+"\n")
    else:assert report==json.loads(saved.read_bytes())
    for game, record in report["games"].items():
        print(game, record["parent"]["best_score"],record["candidate"]["best_score"],report["gates"][game])
    print(report["gates"])
