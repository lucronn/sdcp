"""Forecast the sixteen-game GPU panel using the fitted routes each brief can actually reach."""

import argparse
from collections import defaultdict
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path
from statistics import mean

import forecast


ROOT = Path(__file__).resolve().parents[3]
JUDGE = ROOT / ".state/kaggle-local-judge-20261231"
PANEL = JUDGE / "v5-v8-sixteen"
WARM = ROOT / ".state/kaggle-camera-policies-20261231/landing-and-puzzles/warmed"
REACH = JUDGE / "specialist-coverage"
OUTPUT = PANEL / "route-forecasts"
PRIOR = JUDGE / "participant-imports/selected-player/v5-1393c021ecbd/panel/hosted"
TITLE = "earlier_warmed_specialist"
LINUX = "eligible_linux_change"
PARENT = "previous_kaggle"


def pinned(path, sha):
    if forecast.digest(path) != sha:
        raise ValueError(f"Source differs from the registration at {path}")
    return forecast.read(path)


def seal_before_play(path, value):
    if path.exists():
        created = forecast.read(path)["sealed_utc"]
    else:
        if (PANEL / "gpu/hosted/panel/judge.json").exists() or (PANEL / "gpu/hosted/verification.json").exists():
            raise ValueError("The target GPU result is already available")
        created = datetime.now(timezone.utc).isoformat()
    forecast.seal(path, dict(sealed_utc=created, **value))


def eligible_games(plan, prior, scope):
    titles = [r["game"] for r in prior["per_game"]]
    if len(set(titles)) != 16:
        raise ValueError("Expected sixteen distinct registered games")
    routes = {}
    for role, notebook in plan["participants"].items():
        data = scope[role]
        rows = [r for r in data["briefs"] if r["corpus"] == "judge"]
        if (data["judge"] != plan["schedule"] or data["notebook"] != notebook
                or len(rows) != len(titles) or {r["game"] for r in rows} != set(titles)):
            raise ValueError("Eligibility was measured on another player or registry")
        routes[role] = {r["game"]: r["eligible"] for r in rows}
    if any(routes["v5"].values()):
        raise ValueError("The parent already reaches a registered fitted route")
    return routes["v8"]


def donor_boards(prior, routes, registry, practice, audit):
    boards = defaultdict(list)
    schedule = {r["pair"]: r for r in practice["host"]}
    if {r["pair"] for r in audit["pairs"]} != set(schedule) or len(schedule) != len(audit["pairs"]):
        raise ValueError("The warmed audit differs from its registered pairs")
    targets = {r["game"]: r for r in prior["per_game"]}
    for pair in audit["pairs"]:
        case = schedule[pair["pair"]]
        if any(pair[k] != case[k] for k in ("game", "seed", "seconds", "seed_block", "route")):
            raise ValueError("The archived board differs from its registered conditions")
        game = pair["game"]
        if not routes.get(game):
            continue
        target = targets[game]
        specimen = practice["games"][game]
        if (target["seed"] == pair["seed"] or target["game_seconds"] != pair["seconds"]
                or target["scoring"] != specimen["spec"]["scoring"]
                or specimen["spec"] != registry["registry"]["games"][game]
                or any(registry["gym"]["files"].get(f) != sha for f, sha in specimen["files"].items())):
            raise ValueError(f"An earlier {game} board overlaps the target or uses a different clock, reference or asset")
        child = pair["arms"]["four_specialists"]
        if not child["score_witnesses"] or not sum(child["acknowledged_specialist_moves"].values()):
            raise ValueError(f"The earlier {game} score lacks a camera or delivered specialist input")
        for arm in (child, pair["arms"]["v6"]):
            value = Fraction(arm["capped"])
            if (arm["seed"] != pair["seed"] or arm["seconds"] != pair["seconds"] or arm["raw"] != arm["stock_raw"]
                    or not 0 <= value <= 1):
                raise ValueError("A donor score differs from its stock referee or schedule")
        boards[game].append(dict(seed=pair["seed"], block=pair["seed_block"], raw=child["raw"],
                                 capped=child["capped"], parent_capped=pair["arms"]["v6"]["capped"]))
    for game, matches in routes.items():
        if not matches:
            continue
        rows = boards[game]
        if len(rows) != 2 or {r["block"] for r in rows} != {1, 2} or len({r["seed"] for r in rows}) != 2:
            raise ValueError(f"Expected two earlier independent boards for {game}")
        rows.sort(key=lambda r: r["block"])
    return dict(boards)


def title_predictions():
    payload = PANEL / "payload"
    plan = forecast.read(payload / "registration.json")
    prior = pinned(payload / "v5-kaggle-report.json", plan["files"]["v5-kaggle-report.json"])
    proof = pinned(PRIOR / "verification.json", plan["v5_gpu_verification"])
    registry = pinned(payload / "referee/judge-registration.json", plan["schedule"])
    audit = pinned(WARM / "hosted-audit.json", plan["v8_warmed_comparison"])
    practice = pinned(WARM / "registration.json", audit["registration"])
    collection = forecast.read(WARM / "download/collection.json")
    if (proof["kernel"] != plan["v5_reference"] or proof["status"] != "COMPLETE"
            or proof["report_sha256"] != plan["files"]["v5-kaggle-report.json"]
            or proof["participant_sha256"] != plan["participants"]["v5"]
            or prior["notebook_sha256"] != plan["participants"]["v5"] or prior["registration_sha256"] != plan["schedule"]
            or audit["mode"] != "hosted_gpu" or audit["model"]["transport"] != "flashnext_gpu"
            or audit["sources"] != practice["player_builds"] or audit["sources"]["four_specialists"] != plan["participants"]["v8"]
            or practice["judge_sha256"] != plan["schedule"] or collection["status"] != "COMPLETE"
            or collection["numbered"] != audit["numbered"] or collection["registration"] != audit["registration"]
            or collection["files"]["four-specialist-gpu-evidence.tar.gz"] != audit["archive_sha256"]):
        raise ValueError("The numbered GPU scores, source, schedule or participant differ")
    scope_files = {"v5": REACH / "v5.json", "v8": REACH / "four_specialists.json"}
    routes = eligible_games(plan, prior, {arm: forecast.read(path) for arm, path in scope_files.items()})
    boards = donor_boards(prior, routes, registry, practice, audit)
    games = []
    for row, in forecast.register_rows(prior):
        game = row["game"]
        substitutes = boards.get(game)
        point = float(mean(Fraction(r["capped"]) for r in substitutes)) if substitutes else None
        methods = {}
        for rule in forecast.RULES:
            parent = forecast.reading(row, rule)
            estimate = parent if point is None else dict(recorded=point, bounds=[point, point])
            methods[rule] = {TITLE: estimate, PARENT: parent}
        games.append(dict(game=game, group=row["group"], seed=row["seed"], routes=routes[game], methods=methods))
    return dict(registration=forecast.digest(payload / "registration.json"), code=forecast.digest(Path(__file__)),
                v5_reference=proof["kernel"], v8_donors=audit["numbered"], v8_result_kernel=plan["v8_reference_kernel"],
                scope_sources={k: forecast.digest(p) for k, p in scope_files.items()}, donor_audit=plan["v8_warmed_comparison"],
                participants=plan["participants"], boards=boards, games=games,
                protocol="For an eligible brief, use the mean capped score from two earlier boards played by the exact "
                         "candidate. Else carry the previous numbered player's score. In a second forecast, use the "
                         "previous Kaggle score plus the matched Ubuntu player difference on eligible briefs only. "
                         "Score each method on the same games with point-identified scores; also report sixteen-game "
                         "measurement bounds under each cash rule. These bounds describe counter ambiguity, not forecast error.")


def means(games):
    summary = {}
    for rule in forecast.RULES:
        sets = [r["methods"][rule] for r in games]
        summary[rule] = {k: [mean(row[k]["bounds"][i] for row in sets) for i in (0, 1)] for k in sets[0]}
    return summary


def freeze_title():
    OUTPUT.mkdir(exist_ok=True)
    result = title_predictions()
    before_after = {}
    for game, (first, second) in result["boards"].items():
        before_after[game] = dict(first_seed=first["seed"], second_seed=second["seed"],
                                  earlier_candidate_error=float(abs(Fraction(first["capped"]) - Fraction(second["capped"]))),
                                  same_board_parent_error=float(abs(Fraction(second["parent_capped"]) - Fraction(second["capped"]))))
    result.update(means=means(result["games"]), retrospective_first_to_second_board=before_after)
    path = OUTPUT / "early.json"
    seal_before_play(path, result)
    return path


def freeze_linux():
    early = forecast.read(freeze_title())
    payload = PANEL / "payload"
    plan = pinned(payload / "registration.json", early["registration"])
    raw = forecast.prediction(payload, PANEL / "linux", plan)
    broad_file = PANEL / "forecast.json"
    saved = forecast.read(broad_file)
    if {k: saved[k] for k in raw} != raw:
        raise ValueError("The Linux differences did not reproduce from the two audited arms")
    for pre, row in zip(early["games"], raw["games"], strict=True):
        if any(pre[k] != row[k] for k in ("game", "seed", "group")):
            raise ValueError("The broad and route-specific forecasts use different games")
        for rule in forecast.RULES:
            data = row["methods"][rule]
            data[TITLE] = pre["methods"][rule][TITLE]
            data[LINUX] = data["previous_kaggle_plus_linux_change"] if pre["routes"] else data[PARENT]
    path = OUTPUT / "linux.json"
    seal_before_play(path, dict(early_forecast=forecast.digest(OUTPUT / "early.json"),
                                broad_forecast=forecast.digest(broad_file), means=means(raw["games"]), **raw))
    return path


def settle():
    early_path = freeze_title()
    early = forecast.read(early_path)
    payload = PANEL / "payload"
    plan = pinned(payload / "registration.json", early["registration"])
    base = forecast.read(PANEL / "settlement.json")
    actual = pinned(PANEL / "gpu/hosted/panel/judge.json", base["actual_report"])
    prior = pinned(payload / "v5-kaggle-report.json", plan["files"]["v5-kaggle-report.json"])
    proof = forecast.read(PANEL / "gpu/hosted/verification.json")
    if (base["kernel"] != proof["kernel"] or proof["status"] != "COMPLETE" or proof["report_sha256"] != base["actual_report"]
            or proof["participant_sha256"] != plan["participants"]["v8"] or actual["notebook_sha256"] != plan["participants"]["v8"]
            or proof["kernel"].rsplit("/", 1)[0] != plan["v8_reference_kernel"]):
        raise ValueError("The observed scores belong to a different numbered GPU panel")
    for path in (early_path, OUTPUT / "linux.json"):
        if not path.is_file():
            continue
        predicted = forecast.read(path)
        if path.name == "linux.json" and (predicted["early_forecast"] != forecast.digest(early_path)
                or predicted["broad_forecast"] != base["forecast"]):
            raise ValueError("The Linux forecast does not match the audited broad panel")
        models = list(predicted["games"][0]["methods"][forecast.RULES[0]])
        verified = forecast.evaluate(predicted, actual, prior, dict(plan, models=models))
        seal_time = datetime.fromisoformat(predicted["sealed_utc"])
        forecast.seal(OUTPUT / (path.stem + "-outcome.json"), dict(numbered=base["kernel"], forecast=forecast.digest(path),
                      gpu_report=base["actual_report"], frozen_before_gameplay=seal_time < datetime.fromisoformat(actual["started_utc"]),
                      frozen_before_completion=seal_time < datetime.fromisoformat(actual["finished_utc"]), results=verified))
    return OUTPUT


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("early", "linux", "settle"))
    print({"early": freeze_title, "linux": freeze_linux, "settle": settle}[cli.parse_args().action]())
