"""Play or recheck one disc recording, or compare the seven frozen pairs."""

from argparse import ArgumentParser
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys


PARENT = "d2fb500c476904a6804731b9eddd49c4c1fa2bce81c2663b4574421a2e8b848b"
RETAINED = {
    "full": "09ec150f9b4c2705358053b74deda96ea0b80528b20a3b99213cce41dc524349",
    "original": "d81526976fe5a6ccfbf3380a73ce1da622f7b1feee0e5d7c0c333fb94f1a0fb6",
    "fresh": "20562de214a9a92e27c3029bf55a1c8f5818e685dc904d9ab94f0ef274c5a710",
    "holdout1": "2527eac75a1bb5e50d5fc180618fb1236169813395783ff6f5e6ccecce5fc83b",
    "holdout2": "31401556ce062ab990ec9f1e389368d692a0eef2c442204547166c0f101f442f",
}
ADDITIONAL = {
    "holdout3": ("2026-12-23", "discs-dec28-c", 2797444833),
    "holdout4": ("2026-12-23", "discs-dec28-d", 2407959394),
}
DEFAULT_READER = Path(__file__).resolve().parents[1] / "kaggle_discs"


def load(path, expected):
    if sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError("Changed public referee " + path.name)
    spec = spec_from_file_location(path.stem, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_reader(reader=DEFAULT_READER):
    live = load(Path(reader) / "live.py", "99d4f576b2c8fd3295e2a15bd6b6d0fcc9bb94896f101905e06419d4d16ac543")
    live.CASES.update(ADDITIONAL)
    return live


def checked_game(root, mode, case, plan, live, prior):
    summary = prior.summarize(root, mode, case, plan)
    if mode == "baseline" and case in RETAINED and summary["result_sha256"] != RETAINED[case]:
        raise ValueError("Different retained parent recording for " + case)
    card = live.read(root / mode / case / "result.json")
    inputs = card["inputs"]
    cadence = card["cadence"]
    if not (inputs["notebook"] == card["notebook"] and inputs["case"] == card["case"] == case
            and [inputs["date"], inputs["salt"], inputs["seed"]] == plan["courses"][case]
            and card["seed"] == inputs["seed"] and card["first"]["board"] == live.OPENING
            and card["rendered"] == 1200 and card["seconds"] == 60 and not card["archived"]
            and not card["reasons"] and not card["unseen_or_uncertain_cells"]
            and len(card["relay_ms"]) == cadence["replies"] == 299
            and min(card["relay_ms"]) >= 0 and max(card["relay_ms"]) == card["max_reply_ms"] < 200
            and not any(card[k] for k in ("errors", "dropped", "refused", "relaunches"))
            and not any(cadence[k] for k in ("refused", "dropped", "replaced", "behind", "reloads", "relaunches"))):
        raise ValueError(f"Input, clock or delivery discrepancy in {mode}/{case}")
    history = card["history"]
    black = [move for move in history if move["side"] == "B"]
    board = card["last"]["board"]
    if not (len(history) == len(card["verified_moves"]) == 60 - board.count(".")
            and board == history[-1]["board"] and board.count("B") == summary["black"]
            and board.count("W") == summary["white"] and card["win"] == (summary["margin"] > 0)
            and [m["request"] for m in black] == card["visibly_confirmed_clicks"]
            and len(black) == card["tools"]["click"] == summary["placements"]
            and all(m["request"] <= m["delivered"] <= m["received"] < m["acknowledged"] == m["request"] + 4
                    and m["acknowledged"] <= m["pictured_frame"] for m in black)):
        raise ValueError(f"Placement history discrepancy in {mode}/{case}")
    summary["first_image"] = card["first"]["image"]
    return summary


def compare(freeze, pairs, reader=DEFAULT_READER):
    live = load_reader(reader)
    prior = load(Path(reader) / "compare.py", "03bc3bb244def8d3ce98e2d96a6b3ec117910b9060e8b8a25fffc973d6b6213c")
    plan = live.read(freeze)
    if plan["courses"] != {name: list(spec) for name, spec in live.CASES.items()}:
        raise ValueError("Expected the seven registered courses")
    if plan["notebooks"]["baseline"] != PARENT or plan["notebooks"]["trial"] == PARENT:
        raise ValueError("Expected the selected parent and a distinct challenger")
    players = {}
    for mode in ("baseline", "trial"):
        games = {name: checked_game(pairs, mode, name, plan, live, prior) for name in live.CASES}
        players[mode] = dict(
            notebook=plan["notebooks"][mode], games=games,
            wins=sum(g["margin"] > 0 for g in games.values()),
            first_five_wins=sum(games[k]["margin"] > 0 for k in RETAINED),
            holdout_wins=sum(games[k]["margin"] > 0 for k in ADDITIONAL),
            holdout_margin=sum(games[k]["margin"] for k in ADDITIONAL),
            placements=sum(g["placements"] for g in games.values()),
            longest_ms=max(g["longest_ms"] for g in games.values()),
        )
    base, trial = players["baseline"], players["trial"]
    for case in live.CASES:
        if base["games"][case]["first_image"] != trial["games"][case]["first_image"]:
            raise ValueError("Different pictured opening for " + case)
    gates = dict(
        won_target=trial["games"]["holdout2"]["margin"] > 0,
        four_of_five=trial["first_five_wins"] >= 4,
        retained_wins=all(trial["games"][name]["margin"] > 0 for name in RETAINED
                          if base["games"][name]["margin"] > 0),
        holdout_wins=trial["holdout_wins"] >= base["holdout_wins"],
        holdout_margin=trial["holdout_margin"] >= base["holdout_margin"],
        more_wins=trial["wins"] > base["wins"],
    )
    selected = "trial" if all(gates.values()) else "baseline"
    return dict(players=players, gates=gates, selected=selected, notebook=players[selected]["notebook"],
                freeze_sha256=live.digest(freeze))


def main():
    shared = ArgumentParser(add_help=False)
    shared.add_argument("--reader", type=Path, default=DEFAULT_READER)
    config, command = shared.parse_known_args()
    if command and command[0] in ("play", "check"):
        sys.argv[1:] = command
        load_reader(config.reader).main()
        return
    cli = ArgumentParser(description=__doc__, parents=[shared])
    cli.add_argument("mode", choices=("compare", "play", "check"))
    for key in ("freeze", "pairs", "output"):
        cli.add_argument(key, type=Path)
    args = cli.parse_args()
    report = compare(args.freeze, args.pairs, args.reader)
    load_reader(args.reader).write(args.output, report)
    print(report["gates"], report["selected"])


if __name__ == "__main__":
    main()
