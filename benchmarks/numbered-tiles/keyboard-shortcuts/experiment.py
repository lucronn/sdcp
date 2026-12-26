"""Play and independently score a keyboard Fifteen pair against the frozen release."""
from argparse import ArgumentParser
from pathlib import Path
from statistics import median, quantiles
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "rectangular-boards"))
from archive import export
from audit import measure, read, save
from play import play

CASES = {"development": (4, 4, 274913, "tile", 90),
         "gap": (4, 4, 631784, "gap", 90),
         "tile": (4, 4, 856219, "tile", 90)}


def score(live, case, kit, source, output):
    result = measure(live, case, kit, source, output, cases=CASES, study=HERE)
    rows = {}
    for role, row in result["runs"].items():
        game = live / f"{case}-{role}" / "game"
        turns = [json.loads(line) for line in (game / "turns.jsonl").read_text().splitlines()]
        ms = [t["relay_ms"] for t in turns]
        row["relay_ms"] = {"median": median(ms), "p95": round(quantiles(ms,n=100,method="inclusive")[94],3),
                           "maximum": max(ms)}
        rows[role] = turns
    matched = 0
    for left, right in zip(rows["selected"],rows["trial"],strict=True):
        if (left["frame"],left["image_sha256"],left["tool"],left["params"]) != (
                right["frame"],right["image_sha256"],right["tool"],right["params"]):
            break
        matched += 1
    result["identical_initial_decisions"] = matched
    if matched < len(rows["selected"]):
        result["first_difference"] = {role:{key:turns[matched][key] for key in ("frame","seconds","image_sha256","tool","params")}
                                      for role,turns in rows.items()}
    result["both_finished_cleanly"] = result["passed"] and all(
        row["consecutive_solved_readings"] >= 2 and row["changed_after_win"] == 0
        and row["final"] == [*range(1,16),0] and row["won_s"] is not None for row in result["runs"].values())
    save(output / "result.json",result)
    return result


def run(live, case, upstream, kit, selected, trial, evidence):
    order = ("trial","selected") if case=="gap" else ("selected","trial")
    for role in (*order,"reference"):
        play(live,upstream,kit,trial if role=="trial" else selected,case,role,cases=CASES,study=HERE)
    evidence.mkdir(parents=True,exist_ok=True)
    export(live,case,evidence/(case+".tar.gz"))
    return score(live, case, kit, selected/"installed", evidence/case)


if __name__ == "__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("case",choices=CASES)
    for name in ("live","upstream","kit","selected","trial","evidence"):
        cli.add_argument(name,type=lambda p:Path(p).resolve())
    args=cli.parse_args()
    result=run(args.live,args.case,args.upstream,args.kit,args.selected,args.trial,args.evidence)
    if not result["both_finished_cleanly"]:
        raise SystemExit("Incomplete game. See the recorded result and cameras.")
