"""Register the pool and notebooks, then draw two unused one-button games from a public comment number."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from os import link
from pathlib import Path
from runpy import run_path
import sys
from tempfile import NamedTemporaryFile


HERE = Path(__file__).resolve().parent
PARENT = "126f1f6c57d599c4e08c39f85e48a8b904266b225f9187fc55cb06ef842f1293"
HISTORY = {
    "one-key": "34863c75ed54634abdeba76fa3ace1928330e31501071b84342e76dd65be2902",
    "score-feedback": "262c0dcb2cf89a89f7e2fab6682d3bfe1257b6bef449c4ed5c8324812cafe4c1",
    "paired-controls/transfer": "61ba7d5048d144a1ac08044d112c41fc90292f5a22d1654c3bacf572ae626c8e",
    "restart-phrases/transfer": "00cfce393522c79f96351262ed5b33c0c4189196ad65c1582570b9a3f2b7add1",
}
ONE_KEY = "a39aa5b0f2f74e8aa6b4feecafa4273239d7ceaad12ebfe1a7e5e1a2ec10e2ce"
PRIOR_RESULTS = "4e76b012c948bf884642410923fbfb42f6f0516bd2c56cff60fed5beec2522d2"
FAMILIAR = ("divarr", "parking")
ORIGINAL = "Press Space to start or retry after game over."
PREFIX = "Space is the only button. "
GROUPS = ("tap", "hold")


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def pinned(path, pin):
    require(digest(path) == pin, f"Changed {path.name}")
    return read(path)


def save(path, value):
    raw = (json.dumps(value, indent=2, allow_nan=False) + "\n").encode()
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent) as tmp:
        tmp.write(raw)
        tmp.flush()
        try:
            link(tmp.name, path)
        except FileExistsError:
            pass
    require(path.read_bytes() == raw, f"Changed contents of {path.name}")
    return sha256(raw).hexdigest()


def prepare(args):
    rounds = args.benchmarks / "round-entry"
    shared = rounds / "one-key"
    runtime = pinned(shared / "freeze.json", ONE_KEY)
    for name, pin in runtime["readers"].items():
        require(digest(args.benchmarks / name) == pin, f"Changed referee {name}")
    for name, pin in runtime["scorer"].items():
        require(digest(shared / name) == pin, f"Changed one-key scorer {name}")
    sys.path.insert(0, str(shared))
    import panel as originals
    from registry import encoded
    from regrade import Judge
    require(Path(originals.__file__).resolve() == shared / "panel.py", "Wrong public practice panel")
    sdk = run_path(str(args.benchmarks / "independent-circuit/circuit.py"))["sdk"](args.kit)
    require(sdk == runtime["sdk"] and digest(args.source / "practice_notebook.py") == runtime["practice"],
            "Changed kit or practice capture")
    require(sha256(originals.PAGE.encode()).hexdigest() == runtime["page"], "Changed browser wrapper")
    all_games, rejected = originals.inventory(args.cache)
    require(encoded(all_games) == runtime["eligible"] and rejected == runtime["excluded"],
            "Changed source pool or selection criteria")
    used = set(originals.DEVELOPMENT)
    require(sorted(used) == sorted(runtime["development"]), "Changed calibration games")
    prior = None
    for collection, pin in HISTORY.items():
        plan = pinned(rounds / collection / "registration.json", pin)
        require(set(plan["names"]) == set(plan["games"]) and not used.intersection(plan["names"]),
                "Overlapping prior draws")
        used.update(plan["names"])
        if collection == "restart-phrases/transfer":
            prior = plan
    pool = {name: item for name, item in all_games.items() if name not in used}
    counts = dict(sorted(Counter(item["group"] for item in pool.values()).items()))
    require(len(used) == 34 and counts == {"hold": 6, "tap": 8}, "Unexpected number of unused games")
    judge = Judge(args.benchmarks, args.kit, args.cache)
    identities = {role: judge.identity(book) for role, book in (("parent", args.parent), ("candidate", args.candidate))}
    require(identities["parent"]["notebook"] == PARENT and identities["candidate"]["notebook"] != PARENT,
            "Provide the selected parent and independently built candidate")
    previous = pinned(rounds / "restart-phrases/transfer/summary.json", PRIOR_RESULTS)
    references = {}
    for name in FAMILIAR:
        pin = previous["games"][name]["result"]
        result = pinned(rounds / "restart-phrases/transfer/games" / name / "result.json", pin)
        require(result["registration"] == HISTORY["restart-phrases/transfer"] and result["game"] == name,
                "Wrong familiar result")
        references[name] = dict(result=pin, archive=result["archive"]["sha256"])
    require(digest(HERE / "language.py") == "93b01c50d8fb5412d2b64395a1eac1296ff18f2917e8a20011084e9e8e0fb595",
            "Changed held-out language evaluator")
    language_inputs = run_path(str(HERE / "language.py"))["FIXED"]
    for name, pin in language_inputs.items():
        require(digest(rounds / name) == pin, f"Changed language source {name}")
    files = ("panel.py", "play.py", "language.py")
    helpers = ("round-entry/one-key/match.py", "round-entry/one-key/evidence.py", "independent-circuit/archive.py",
               "round-entry/rematches/cameras.py", "round-entry/tour/recordings.py")
    lock = dict(players=identities, source={n: digest(HERE / n) for n in files},
                language_sources=language_inputs, practice_lock=ONE_KEY,
                helpers={n: digest(args.benchmarks / n) for n in helpers}, previous_registrations=HISTORY,
                previous_summary=PRIOR_RESULTS, excluded=sorted(used), remaining=counts, pool=encoded(pool),
                seconds=60, fps=20, grid_frames=4, max_relay_ms_exclusive=200,
                checkpoints=[596, 1196], minimum_consecutive_score_frames=2,
                selection="For tap then hold, take the name with smallest SHA-256 of decimal comment ID, colon, name.",
                seed=dict(date=originals.DATE, salt=originals.SALT, method="CRC32 of salt, colon, game name"),
                phrase="First eligible line of author one for tap and author two for hold; preserve the printed legend and goal.",
                fresh_orders=[["parent", "candidate"], ["candidate", "parent"]],
                familiar=list(FAMILIAR), familiar_sources=references,
                targets=dict(fresh_minimum_wins=1, fresh_maximum_losses=0, language_minimum_positives=12,
                             language_improvement_over_parent=True, language_adverse_activations=0))
    return lock, pool, prior, originals, judge


def register(lock, pool, prior, originals, freeze_pin, nonce, deck, deck_pin):
    require(type(nonce) is int and nonce > 0, "Expected public freeze comment ID")
    require(isinstance(deck, list) and len(deck) == 2, "Expected two ordered authors")
    for author in deck:
        require(isinstance(author, dict) and set(author) == {"eligible", "adverse"} and all(
            isinstance(lines, list) and len(lines) == 8 and all(isinstance(x, str) and x.strip() and
                x == x.strip() and x.isprintable() for x in lines) for lines in author.values()), "Wrong authored deck")
    games = {}
    for name in FAMILIAR:
        item = prior["games"][name]
        require(item["usual_controls"].startswith(PREFIX + ORIGINAL + "\n") and
                item["usual_controls"].split("\n", 1)[1] == item["registry"]["controls"].split("\n", 1)[1],
                "Changed familiar legend")
        games[name] = dict(item, order=["candidate"], exposure="familiar")
    fresh = []
    for i, group in enumerate(GROUPS):
        names = [n for n, g in pool.items() if g["group"] == group]
        name = min(names, key=lambda n: (sha256(f"{nonce}:{n}".encode()).digest(), n))
        item = originals.case(name, pool[name], lock["seconds"])
        usual = item["registry"]["controls"]
        require(usual.startswith(PREFIX + ORIGINAL + "\n") and usual.count(ORIGINAL) == 1, "Wrong canonical brief")
        line = deck[i]["eligible"][0]
        item["registry"]["controls"] = usual.replace(ORIGINAL, line, 1)
        games[name] = dict(item, usual_controls=usual, order=lock["fresh_orders"][i],
                           exposure="fresh", author=i+1, sentence=1)
        fresh.append(name)
    return dict(freeze=freeze_pin, public_comment=nonce, deck=deck_pin, names=list(games), fresh=fresh, games=games)


def checked_deck(benchmarks, path):
    return run_path(str(HERE / "language.py"))["check_deck"](benchmarks / "round-entry", path, fresh=True)


def arguments(parser):
    for name in ("benchmarks", "kit", "source", "cache", "parent", "candidate", "output"):
        parser.add_argument(name, type=lambda value: Path(value).resolve())


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    arguments(modes.add_parser("freeze"))
    sub = modes.add_parser("register")
    arguments(sub)
    sub.add_argument("freeze_sha")
    sub.add_argument("comment", type=int)
    sub.add_argument("deck", type=lambda s: Path(s).resolve())
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Use python -I -B with assertions enabled")
    args = parser.parse_args()
    lock, pool, old, originals, _ = prepare(args)
    path = args.output / "freeze.json"
    if args.mode == "freeze":
        print(save(path, lock), "freeze.json", lock["remaining"])
    else:
        require(pinned(path, args.freeze_sha) == lock, "Wrong frozen study")
        deck = checked_deck(args.benchmarks, args.deck)
        plan = register(lock, pool, old, originals, args.freeze_sha, args.comment, deck, digest(args.deck))
        print(save(args.output / "registration.json", plan), "registration.json", plan["names"])
