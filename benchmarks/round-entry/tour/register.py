"""Pin the first rematch of each published set and verify the two release notebooks."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys


GAMES = ("runner", "drag", "aim", "columns", "discs", "field")
ROUNDS = (
    ".", "followup", "transfer", "meaning", "confidence", "scope", "roles",
    "readout", "visible", "recovery", "bindings", "launch", "crossed",
    "continue", "ground", "contrast", "intent", "resolve", "caption", "pairing",
)
BUILDS = {"r19": "caption", "r24": "contrast-checks"}
RANKED = "34ba5f74331404a30becdd0f58142ab0566c4cdf056124175f63f7c8af242baa"


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def check_release(benchmarks, root, book):
    build = read(root / "build.json")
    assert digest(book) == build["notebook"] and book.stat().st_size == build["size"]
    unpack = run_path(str(benchmarks / "submission-output/compact-policy-sources/notebook_imports.py"))
    sources = unpack["python_cells"](read(book))
    modules = {name: sha256(code).hexdigest() for name, code in sources}
    assert modules == build["files"] and len(modules) == 34
    tests = read(root / "tests.json")
    assert tests["notebook"] == build["notebook"] and tests["successful"]
    assert tests["tests"] == 1112 and tests["skipped"] == tests["errors"] == 0
    return build["notebook"]


def check_set(study, original, later, common):
    path = study / later / "rematch"
    files = ("registration.json", "controls.json", "results.json")
    pins = {name: digest(path / name) for name in files}
    plan, controls, results = (read(path / name) for name in files)
    first = read(study / original / "fresh/registration.json")
    cases = plan["cases"]
    assert first["cases"] == cases and tuple(cases) == GAMES
    assert plan["controls"] == pins["controls.json"]
    assert results["registration"] == pins["registration.json"]
    assert plan["books"]["ranked"] == RANKED
    for key, expected in common.items():
        assert plan[key] == expected, f"{later} used different {key}"
    assert set(controls["verified"]) == set(GAMES)
    for game, case in cases.items():
        fixture = study / original / "independent/games" / game
        assert digest(fixture.with_suffix(".html")) == case["html"]
        assert digest(fixture.with_suffix(".json")) == case["manifest"]
        assert case["game"] == game and case["seconds"] == 30 and case["viewport"] == [640, 400]
        assert controls["observations"][game]["score"] > 0
        for role, notebook in plan["books"].items():
            card = results["games"][game]["players"][role]
            assert card["notebook"] == notebook and card["seed"] == case["seed"]
            assert card["steps"] == 149 and card["pictures"] == 596 and card["receipts"] == 148
        archive = f"cameras/{game}.tar.xz"
        pins[archive] = digest(path / archive)
    return dict(fixtures=original, files=pins), [c["html"] for c in cases.values()]


def register(benchmarks, kit, source, ranked, r19, r24):
    study = benchmarks / "round-entry"
    assert digest(ranked) == RANKED
    books = dict(ranked=RANKED, r19=check_release(benchmarks, study / BUILDS["r19"], r19),
                 r24=check_release(benchmarks, study / BUILDS["r24"], r24))
    sample = read(study / "pairing/rematch/registration.json")
    readers = {name: digest(benchmarks / name) for name in sample["readers"]}
    sdk = {str(p.relative_to(kit)): digest(p)
           for package in ("gga", "kaggle_evaluation")
           for p in sorted((kit / package).rglob("*.py"))}
    common = dict(fps=20, grid=4, max_relay_ms=200, sdk=sdk, readers=readers,
                  practice=digest(source / "practice_notebook.py"))
    registrations = {}
    seen = set()
    for original, later in zip(ROUNDS[:-1], ROUNDS[1:], strict=True):
        record, fixtures = check_set(study, original, later, common)
        registrations[later] = record
        seen.update(fixtures)
    assert len(seen) == 114 and len(registrations) == 19
    return dict(books=books, games=len(seen), turns=149, points_per_game=8, **common,
                sets=registrations)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for arg in ("benchmarks", "kit", "source", "ranked", "r19", "r24"):
        cli.add_argument(arg, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    print(json.dumps(register(**vars(args)), indent=2))
