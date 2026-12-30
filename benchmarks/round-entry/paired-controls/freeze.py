"""Commit the players and eligibility rule before publishing any new game names."""
from argparse import Namespace
from hashlib import sha256
from pathlib import Path
import re
from runpy import run_path


HERE = Path(__file__).resolve().parent
R30_BUILD = "f17f4bf4ba6b56ab1dee8a21e836619391e1446097bfd1d50cf15f42900a39bf"
ORDER = ("r30", "r31", "r389", "periodic")
TARGETS = dict(seconds=60, opponent="r30", minimum_wins=1, maximum_losses=0)


def paired(instructions):
    text = instructions.lower()
    if "[hold]" not in text:
        return False
    if "[release]" in text:
        return True
    tap = "[tap]" in text or "[press]" in text
    return tap and re.search(r"\b(?:jump|leap|hop)\b", text) is not None


def inputs(args):
    """Recheck both registered panels and all four packages before inspecting eligibility."""
    study = args.benchmarks / "round-entry"
    combined = run_path(str(study / "combined/replay.py"))
    judge, prior, original = combined["panel"](Namespace(**vars(args), build=args.r30))
    from panel import control_book, digest, read

    assert digest(args.r30 / "build.json") == digest(study / "combined/build.json") == R30_BUILD
    books = {role: args.books / f"{role}.ipynb" for role in ("periodic", "r389")}
    books.update(r30=args.r30 / "sdcp-contest.ipynb", r31=args.r31 / "sdcp-contest.ipynb")
    players = {role: judge.identity(books[role]) for role in ORDER}
    first, second = [read(study / folder / "freeze.json") for folder in ("one-key", "score-feedback")]
    for role in ("periodic", "r389"):
        assert players[role] == first["players"][role] == second["players"][role]
    assert books["periodic"].read_bytes() == control_book("periodic")
    assert players["r30"] == original
    candidate = read(args.r31 / "build.json")
    assert candidate["previous"] == original["notebook"]
    assert candidate["patches"] == read(study / "combined/build.json")["patches"] | {
        "paired.patch": digest(HERE / "paired.patch")
    }
    files = candidate["files"]
    assert players["r31"] == dict(notebook=candidate["notebook"], modules=files)
    assert files.keys() == original["modules"].keys() and len(files) == 34
    assert [key for key in files if files[key] != original["modules"][key]] == ["agent.py"]
    assert not read(args.r31 / "imports.json")["errors"]
    assert all(digest(args.r31 / "modules" / name) == pin for name, pin in files.items())
    return judge, books, players, prior, first, second


def eligible(cache, prior, first, second):
    from panel import DEVELOPMENT, inventory
    from registry import encoded

    cases, rejected = inventory(cache)
    assert encoded(cases) == first["eligible"] and rejected == first["excluded"]
    assert list(DEVELOPMENT) == first["development"]
    pool = {name: spec for name, spec in cases.items() if name not in second["omitted"]}
    assert encoded(pool) == second["pool"]
    used = set(DEVELOPMENT).union(prior["names"])
    assert len(used) == 18 and set(second["omitted"]) <= used <= cases.keys()
    selected = {name: cases[name] for name in sorted(cases.keys() - used)
                if paired(cases[name]["instructions"])}
    if len(selected) != 4:
        raise ValueError(f"Expected four unused paired controls, found {len(selected)}")
    return selected


def freeze(args):
    judge, books, players, prior, first, second = inputs(args)
    from panel import DATE, PAGE, SALT, digest
    from registry import encoded

    assert digest(args.cache / "bundle.js") == first["bundle"] == second["bundle"]
    assert all(digest(args.cache / name) == pin for name, pin in first["notices"].items())
    assert sha256(PAGE.encode()).hexdigest() == first["page"]
    selected = eligible(args.cache, prior, first, second)
    study = args.benchmarks / "round-entry"
    helpers = ("combined/replay.py", "tap-response/board_trial.py", "rising-score/trial.py",
               "one-key/explain.py", "rematches/cameras.py", "tour/recordings.py",
               "../independent-circuit/archive.py")
    frozen = dict(
        registrations=prior["registrations"],
        prior_locks={key: digest(study / key / "freeze.json") for key in prior["registrations"]},
        players=players, builds=dict(r30=R30_BUILD, r31=digest(args.r31 / "build.json")),
        code={name: digest(HERE / name) for name in ("freeze.py", "transfer.py", "paired.patch")},
        helpers={name: digest(study / name) for name in helpers},
        practice=first["practice"], readers=first["readers"], sdk=first["sdk"],
        scorer=first["scorer"] | second["reuse"], bundle=first["bundle"], page=first["page"],
        collection=first["collection"], git_files=first["git_files"], notices=first["notices"],
        rule="All unused [hold] with [release], or [hold] with [tap] or [press] and a whole word jump, leap or hop",
        eligible=encoded(selected), count=len(selected), selection="alphabetical, rotate order left by one per game",
        order=list(ORDER), date=DATE, salt=SALT, seconds=60, fps=20, grid=4, viewport=[640, 400],
        cutoffs=[596, 1196], minimum_consecutive=2, relay_below_ms=200, targets=TARGETS,
    )
    return frozen, selected, judge, books


def register(selected, lock):
    from panel import case

    games = {}
    for index, (name, spec) in enumerate(selected.items()):
        item = case(name, spec, 60)
        item["order"] = list(ORDER[index:] + ORDER[:index])
        games[name] = item
    return dict(freeze=lock, names=list(games), games=games, targets=TARGETS)
