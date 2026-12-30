"""Record one written-control game through the registered one-key organizer."""
from fcntl import LOCK_EX, LOCK_NB, flock
import json
from pathlib import Path
from runpy import run_path


panel = run_path(str(Path(__file__).with_name("panel.py")))
read, digest, save = (panel[key] for key in ("read", "digest", "save"))
ROLES = ("parent", "candidate")


def identity(args, role):
    player = args.judge.identity(args.books[role])
    assert player["notebook"] == args.pins[role]
    return player


def inputs(args, game, role):
    case = args.cases[game]
    assert case["game"] == game and role in ROLES
    return dict(game=game, role=role, order=case["order"], seconds=case["seconds"], seed=case["seed"],
                registration=digest(args.out / "registration.json"), notebook=args.pins[role])


def failure(folder, attempt, role, reason, judge):
    """Publish the failed clock and evidence hashes. Keep original logs and pictures locally."""
    records = {name: digest(folder / name) for name in judge.board["FILES"] if (folder / name).is_file()}
    info = dict(role=role, attempt=attempt, reason=reason, evidence=records)
    log = folder.with_suffix(".log")
    if log.is_file():
        info["log"] = digest(log)
    if "practice.json" in records:
        try:
            run = read(folder / "practice.json")
        except (ValueError, UnicodeError):
            return info
        names = ("steps", "refused", "agent_errors", "dropped", "missed_reply_clocks", "decision_grid")
        info["clock"] = {name: run.get(name) for name in names}
    return info


def capture(args):
    game, role = args.game, args.role
    player = identity(args, role)
    root = args.out / "scratch" / game / role
    root.mkdir(parents=True, exist_ok=True)
    with (root / "capture.lock").open("a") as lock:
        flock(lock, LOCK_EX | LOCK_NB)
        save(root / "inputs.json", inputs(args, game, role))
        valid = root / "valid.json"
        if valid.exists():
            return read(valid)
        attempt = 1
        while (root / f"{attempt}.failed.json").exists():
            attempt += 1
        folder = root / str(attempt)
        log = folder.with_suffix(".log")
        try:
            if not (folder.exists() or log.exists()):
                with log.open("x") as output:
                    args.originals.play(args, args.cases[game], args.books[role], folder, output)
            args.judge.installed(folder / "notebook", player)
            card, _, _ = args.judge.measure(folder, args.cases[game], role, player)
        except Exception as exc:
            save(root / f"{attempt}.failed.json", failure(folder, attempt, role, type(exc).__name__, args.judge))
            raise
        result = dict(attempt=attempt, recorded=card)
        save(valid, result)
        return result


if __name__ == "__main__":
    print(json.dumps(capture(panel["arguments"]("capture")), indent=2, allow_nan=False))
