"""Restore the stock games and summarize the five complete native maze outcomes."""
from argparse import ArgumentParser
from hashlib import file_digest
import json
from pathlib import Path
import runpy
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]


def read(path):
    return json.loads(path.read_bytes())


def stock_check(archive, study=HERE):
    counts = tuple(read(study / "practice.json")["test_counts"])
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        subprocess.run(["tar","-xf",archive,"-C",work],check=True)
        verify = runpy.run_path(str(BENCH / "three-in-a-row/check_compatibility.py"))["check"]
        result = verify(work, study, counts)
        if not result["passed"] or result != read(work / "comparison.json"):
            raise ValueError("The notebooks, saved tables or registered stock games did not qualify")
    with archive.open("rb") as data:
        return {"archive_sha256":file_digest(data,"sha256").hexdigest(), "report":result}


def complete(game):
    return (game["game_seconds"] == 600 and game["wall_cap"] is None and game["organizer_status"] == "ok"
            and game["decisions"] == game["accepted"] == 2999
            and not any(game[k] for k in ("missing", "action_errors", "agent_errors", "dropped", "refused", "replaced")))


def outcome(game):
    card = game["card"]
    if not card["verified_finish"]:
        return None
    if game["controls_after_card"] != 0:
        raise ValueError("The notebook moved after the finish screen")
    minutes, seconds, millis = card["printed_time"].split(":")
    return f"{minutes}:{seconds}.{millis}"


def qualify(package, stock, games, transfer, restored):
    pins = read(HERE/"builds.json")
    book = package["notebook"]
    if (book != pins["trial"]["notebook"] or package["installed_tests"] != 701
            or package["river"]["turns"] != package["river"]["matching"] or package["river"]["matching"] != 2991
            or set(package["minefields"]) != set("abcdefl")
            or not all(r["turns"] == r["matching"] == 299 for r in package["minefields"].values())):
        raise ValueError("Earlier recordings or the clean installed package differ")
    if set(games) != {"May","July","February","December","April"}:
        raise ValueError("Five native first attempts are needed for the registered selection review")
    report = stock["report"]
    if (not report["passed"] or set(report["save_layouts"]) != {"nested","flat"}
            or any(s["notebook"] != book for s in report["save_layouts"].values())
            or len(report["stock"]) != 4 or not all(g["qualifies"] for g in report["stock"].values())):
        raise ValueError("The reported stock installation is different")
    scores = {}
    for name,record in games.items():
        baseline, trial = record["baseline"], record["trial"]
        if (not record["same_opening"] or trial["notebook"] != book
                or baseline["notebook"] != pins["release"]["notebook"] or baseline["seed"] != trial["seed"]
                or not complete(baseline) or not complete(trial) or trial["accepted"] != record["original_moves_reproduced"]):
            raise ValueError(f"{name} has an incomplete camera, differing opening or control error")
        scores[name] = {"previous":outcome(baseline), "trial":outcome(trial),
                        "verified_finish":trial["card"]["verified_finish"], "controls_after_card":trial["controls_after_card"],
                        "decisions":trial["accepted"], "missed":trial["missing"], "run":record["run"]}
    retained = all(row["verified_finish"] and row["controls_after_card"] == 0 for row in scores.values())
    if (not retained or games["May"]["baseline"]["card"]["verified_finish"]
            or not all(games[n]["baseline"]["card"]["verified_finish"] for n in ("July","February","December","April"))):
        raise ValueError("The May gain and preservation of previous finishes were not both demonstrated")
    original, revised = transfer["baseline"], transfer["trial"]
    if (not transfer["same_opening"] or original["seed"] != revised["seed"] or not complete(original) or not complete(revised)
            or original["notebook"] != pins["release"]["notebook"] or revised["notebook"] != book
            or transfer["original_moves_reproduced"] != revised["accepted"]):
        raise ValueError("The registered September first attempts are incomplete or differ at the opening")
    checked_games = {name: (game["trial"], game["sha256"]) for name, game in games.items()}
    checked_games["September release"] = original, transfer["control_sha256"]
    checked_games["September trial"] = revised, transfer["sha256"]
    for label, (game, digest) in checked_games.items():
        verification = restored[label]
        route, score = verification["route"], verification["score"]
        if (not route["all_route_fields_equal"] or route["notebook"] != game["notebook"]
                or route["archive_sha256"] != digest or score["archive_sha256"] != digest
                or route["matching_decisions"] != game["accepted"] or score["accepted"] != game["accepted"]
                or score["printed_time"] != game["card"].get("printed_time")
                or score["verified_finish"] != game["card"]["verified_finish"]):
            raise ValueError(f"{label}: independent route or finish evidence is missing")
    return {"selected":book,"source":package["source"],"games":scores,"installed_tests":package["installed_tests"],
            "september":{"previous":outcome(original), "trial":outcome(revised),
                         "control_run":transfer["control_run"], "trial_run":transfer["run"],
                         "matching_controls":transfer["comparison"]["controls"]["matching"],
                         "matching_pictures":transfer["comparison"]["pictures"]["matching"]},
            "independent_checks":{name: value["run"] for name, value in restored.items()},
            "stock":stock["run"],"stock_actions":sum(g["matching_controls"] for g in report["stock"].values()),
            "stock_pictures":sum(g["matching_pictures"] for g in report["stock"].values()),"save_layouts":2,
            "prior_river_controls":package["river"]["matching"],
            "prior_minefield_controls":sum(r["matching"] for r in package["minefields"].values())}


if __name__ == "__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("stock_archive",type=Path)
    cli.add_argument("--stock-run",required=True)
    cli.add_argument("--review-selection",action="store_true")
    a=cli.parse_args()
    result={**stock_check(a.stock_archive),"run":a.stock_run}
    if a.review_selection:
        result=qualify(read(HERE/"source-checks.json"), result, read(HERE/"outcomes.json"),
                       read(HERE/"september.json"), read(HERE/"verification.json"))
    print(json.dumps(result,indent=2))
