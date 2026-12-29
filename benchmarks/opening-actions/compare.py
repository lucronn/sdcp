"""Grade the four camera pairs with #383's outcome readers and the new three-gain threshold."""
from argparse import ArgumentParser
import json
from pathlib import Path
from runpy import run_path


driver = run_path(str(Path(__file__).with_name("play.py")))
digest = driver["digest"]


def decision(judge, plan, report):
    games, matching = report["games"], report["matching"]
    assert games.keys() == matching.keys() == plan["cases"].keys()
    for name, pair in games.items():
        assert pair.keys() == plan["notebooks"].keys()
        case = plan["cases"][name]
        for role, card in pair.items():
            assert card["notebook"] == plan["notebooks"][role] and card["seed"] == case["seed"]
            assert card["outcome"]["target"] == case["target"]
            assert card["target_met"] == (card["outcome"]["count"] >= case["target"])
        match = matching[name]
        through = match["first_different_action"] or pair["parent"]["pictures"]
        assert match["matched_through_change"] == (match["matching_prefix"] >= through)
    result = judge["decision"](games)
    same_inputs = all(match["matched_through_change"] for match in matching.values())
    result["passed"] = same_inputs and result["achieved"]["trial"] == 4 and len(result["improved"]) >= 3
    return result


def checked(lab, benchmarks):
    plan = driver["check"](lab, benchmarks)
    score = json.loads((lab / "comparison.json").read_bytes())
    assert digest(lab / "browser-freeze.json") == score["freeze_sha256"]
    assert score["grader"] == plan["judge"] and score["original_grader"] == driver["PINS"]["compare.py"]
    judge = driver["previous"](benchmarks, "compare.py")
    assert score["protocol"] == judge["PROTOCOL"]
    assert all(score[key] == value for key, value in decision(judge, plan, score).items())
    return plan, score


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("lab", "benchmarks", "kit", "output"):
        cli.add_argument(field, type=lambda s: Path(s).resolve())
    args = cli.parse_args()
    if not __debug__:
        cli.error("The public camera readers require assertions")
    plan = driver["check"](args.lab, args.benchmarks)
    judge = driver["previous"](args.benchmarks, "compare.py")
    # measure() verifies each incoming instruction, camera, reply and receipt.
    # It supplies the registered fields to the memory, pointer and flight judges.
    report = judge["measure"](args.lab, args.benchmarks, args.kit, plan)
    report.update(decision(judge, plan, report), freeze_sha256=digest(args.lab / "browser-freeze.json"),
                  grader=plan["judge"], original_grader=driver["PINS"]["compare.py"], protocol=judge["PROTOCOL"])
    judge["driver"]["save"](args.output, report)
    print(report["totals"], report["achieved"], report["improved"])
    raise SystemExit(0 if report["passed"] else 1)
