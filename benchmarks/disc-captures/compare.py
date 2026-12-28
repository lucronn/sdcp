"""Apply the pre-game selection criteria to ten independently checked result cards."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from statistics import median


def read(path):
    return json.loads(path.read_bytes())


def summarize(root, mode, course, plan):
    path = root / mode / course / "result.json"
    card = read(path)
    identity = sha256(json.dumps(card["inputs"], sort_keys=True).encode()).hexdigest()
    if identity != plan["inputs"][mode][course] or card["notebook"] != plan["notebooks"][mode]:
        raise ValueError(f"{mode}/{course} was played with different inputs")
    if not (card["passed"] and card["eligible"] and card["terminal"]
            and card["turns"] == card["verified_requests"] == 299
            and card["frames"] == 1196 and card["following_acknowledgments"] == 298
            and card["max_reply_ms"] < 200 and not card["unreconciled_frames"]):
        raise ValueError(f"{mode}/{course} failed verification")
    discs = card["last_visible_count"]
    margin = discs["black"] - discs["white"]
    clicks = len(card["black_clicks"])
    if clicks != len(card["visibly_confirmed_clicks"]) or margin != card["margin"]:
        raise ValueError("Inconsistent count")
    return dict(seed=card["seed"], opening=card["first"]["board"], **discs, margin=margin,
                placements=clicks, turns=len(card["history"]), passes=len(card["passes"]),
                terminal_s=card["history"][-1]["pictured_frame"] / 20,
                median_ms=median(card["relay_ms"]), longest_ms=card["max_reply_ms"],
                result_sha256=sha256(path.read_bytes()).hexdigest())


def compare(freeze, root):
    plan = read(freeze)
    cases = ["full", "original", "fresh", "holdout1", "holdout2"]
    if list(plan["courses"]) != cases:
        raise ValueError("Expected the five fixed courses")
    players = {}
    for mode in ("baseline", "trial"):
        games = {case: summarize(root, mode, case, plan) for case in cases}
        for case, game in games.items():
            if game["seed"] != plan["courses"][case][2]:
                raise ValueError("Different seed")
        players[mode] = dict(
            games=games, notebook=plan["notebooks"][mode],
            wins=sum(g["margin"] > 0 for g in games.values()),
            placements=sum(g["placements"] for g in games.values()),
            fixed_wins=sum(games[k]["margin"] > 0 for k in cases[1:]),
            fixed_margin=sum(games[k]["margin"] for k in cases[1:]),
            holdout_margin=sum(games[k]["margin"] for k in cases[-2:]),
            longest_ms=max(g["longest_ms"] for g in games.values()),
        )
    base, trial = players["baseline"], players["trial"]
    for case in cases:
        if base["games"][case]["opening"] != trial["games"][case]["opening"]:
            raise ValueError("Different starting boards")
    if not base["wins"]:
        raise ValueError("No reference win")
    gates = dict(won_full=trial["games"]["full"]["margin"] > 0,
                 won_fixed=trial["fixed_wins"] > 0,
                 improved=trial["fixed_margin"] > base["fixed_margin"],
                 fresh=trial["holdout_margin"] >= base["holdout_margin"])
    choice = "trial" if all(gates.values()) else "baseline"
    return dict(players=players, gates=gates, selected=choice, notebook=players[choice]["notebook"],
                freeze_sha256=sha256(freeze.read_bytes()).hexdigest())


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("freeze", "pairs", "output"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    result = compare(args.freeze, args.pairs)
    with args.output.open("x") as stream:
        print(json.dumps(result, indent=2), file=stream)
    for name, player in result["players"].items():
        print(name, {k: v for k, v in player.items() if k != "games"})
    print(result["gates"], result["selected"])
