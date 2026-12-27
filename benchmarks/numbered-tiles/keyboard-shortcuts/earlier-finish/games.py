"""Play a registered Fifteen pair or independently recount its saved cameras."""
from argparse import ArgumentParser
import ctypes
from hashlib import sha256
import json
from multiprocessing import get_context
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
KEYBOARD = HERE.parent
PILOT = KEYBOARD / "native-route-pilot"
sys.path.insert(0, str(KEYBOARD))
from experiment import export, measure, play, read, save

complete = run_path(str(PILOT / "pilot.py"))["complete"]
CASES = {
    "prior-tile": (4, 4, 596243, "tile", 90),
    "prior-gap": (4, 4, 713986, "gap", 90),
    "prior-last": (4, 4, 462817, "tile", 90),
    "new-gap": (4, 4, 592147, "gap", 90),
    "new-tile": (4, 4, 809361, "tile", 90),
}


def check_player(folder, pin, role):
    if sha256((folder / "agent.py").read_bytes()).hexdigest() != pin["agent"]:
        raise ValueError(f"Agent source differs from the registered player in {folder}")
    library = ctypes.CDLL(str(folder / "fifteen_walk_v1.so"))
    if not hasattr(library, "shorter_fifteen_route"):
        raise ValueError(f"Missing native route search in {folder}")
    if role == "trial" and not hasattr(library, "estimated_fifteen_route"):
        raise ValueError(f"Missing bounded second search in {folder}")


def play_pair(case, root, kit, selected, trial, upstream):
    games = root / "games"
    archive = root / (case + ".tar.gz")
    players = {"selected": selected, "trial": trial}
    order = ("trial", "selected") if CASES[case][3] == "gap" else ("selected", "trial")
    if archive.exists() or any((games / f"{case}-{role}").exists() for role in (*order, "reference")):
        raise FileExistsError("Use a new destination to preserve the first attempts")
    pins = read(HERE / "builds.json")
    if pins["selected"]["notebook"] != read(HERE / "release.json")["notebook"]:
        raise ValueError("Selected notebook differs from the registered release")
    for role, package in players.items():
        if sha256((package / "sdcp-contest.ipynb").read_bytes()).hexdigest() != pins[role]["notebook"]:
            raise ValueError(f"Unexpected {role} notebook")
        check_player(package / "installed", pins[role], role)
    for role in (*order, "reference"):
        play(games, upstream, kit, players.get(role, selected), case, role, cases=CASES, study=HERE)
    export(games, case, archive)
    for role in order:
        check_player(games / f"{case}-{role}/game/notebook", pins[role], role)


def recount(case, root, kit, source):
    """Read independent glyphs and actual input receipts. Keep the cameras read-only."""
    if not __debug__:
        raise RuntimeError("Run the picture checks with assertions enabled")
    output = root / case
    output.mkdir(parents=True)
    score = measure(root / "games", case, kit, source, output, cases=CASES, study=HERE)
    pins = read(HERE / "builds.json")
    for role, row in score["runs"].items():
        game = root / "games" / f"{case}-{role}" / "game"
        practice = read(game / "practice.json")
        official, = read(game / "gga_run_details.json")["per_game_results"]
        render = official["render_stats"]
        elapsed = [json.loads(line)["relay_ms"] for line in (game / "turns.jsonl").read_bytes().splitlines()]
        row["maximum_reply_ms"] = max(elapsed)
        row["replies_over_200_ms"] = sum(ms > 200 for ms in elapsed)
        row["input_timeouts"] = render["input_timeouts"]
        row["swaps_sha256"] = sha256((output / (role + "-swaps.json")).read_bytes()).hexdigest()
        row["complete"] = (
            complete(row)
            and all(0 <= ms <= 200 for ms in elapsed)
            and row["input_timeouts"] == 0
            and practice["source_sha256"] == pins[role]["agent"]
            and row["notebook"] == pins[role]["notebook"]
            and official["game_id"] == practice["game"] == "board"
            and official["seed"] == practice["seed"]
            and not official.get("first_attempt")
            and render["wall_capped_s"] is None
            and render["game_s"] == score["seconds"]
        )
    score["passed"] = score["identical_opening"] and all(row["complete"] for row in score["runs"].values())
    save(output / "result.json", score)
    return score


def replay_trial(case, root, kit, trial):
    check_player(trial / "installed", read(HERE / "builds.json")["trial"], "trial")
    replay = run_path(str(PILOT / "trace.py"))["replay"]
    game = root / "games" / f"{case}-trial/game"
    trace = replay(game, trial, kit, KEYBOARD, builds=HERE / "builds.json")
    if trace["matching_decisions"] != 449:
        raise ValueError("Trial must reproduce all 449 original replies")
    save(root / case / "trace.json", trace)


def absolute(value):
    return Path(value).resolve()


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("case", choices=CASES)
    for name in ("root", "kit", "selected"):
        cli.add_argument(name, type=absolute)
    cli.add_argument("trial", nargs="?", type=absolute)
    cli.add_argument("upstream", nargs="?", type=absolute)
    cli.add_argument("--recount", action="store_true", help="Read extracted cameras in ROOT/games")
    args = cli.parse_args()
    if not __debug__:
        cli.error("Enable assertions for the organizer and picture checks")
    if args.recount and args.upstream:
        cli.error("Omit UPSTREAM for a recount")
    if (args.root / args.case).exists():
        cli.error("Choose a new output directory for the scorecard")
    if not args.recount:
        if not args.trial or not args.upstream:
            cli.error("Live play requires TRIAL and UPSTREAM")
        play_pair(args.case, args.root, args.kit, args.selected, args.trial, args.upstream)
    result = recount(args.case, args.root, args.kit, args.selected / "installed")
    for role, row in result["runs"].items():
        print(role, row["confirmed_swaps"], row["won_s"], row["maximum_reply_ms"], row["complete"], flush=True)
    if args.trial:
        # Isolate the trial's imports from the selected player's picture scorer.
        child = get_context("spawn").Process(target=replay_trial, args=(args.case, args.root, args.kit, args.trial))
        child.start()
        child.join()
        if child.exitcode != 0:
            raise SystemExit("The trial replay failed")
    if not result["passed"]:
        raise SystemExit("Incomplete picture, timing or input evidence")
