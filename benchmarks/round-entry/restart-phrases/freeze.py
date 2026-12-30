"""Freeze a one-button panel before receiving a public draw number or any entry phrases."""
from collections import Counter
from hashlib import sha256
from os import environ
from pathlib import Path
from runpy import run_path
from shutil import copyfile
from subprocess import run
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
comparison = run_path(str(HERE / "compare.py"))
ORDER = ("r32", "r33", "r389", "periodic", "usual")
GROUPS = ("tap", "hold")
PER_GROUP = 6
ORIGINAL = comparison["ORIGINAL"]
TARGETS = dict(seconds=60, scored=6, wins_over_r32=3, losses_to_r32=0, wins_over_periodic=2)


def previous(args):
    """Use the earlier comparison's checks on both panels, the third draw and all three builds."""
    rounds = args.benchmarks / "round-entry"
    transfer = rounds / "paired-controls/transfer"
    study, report, _ = comparison["baseline"](args)
    from panel import digest, read

    assert report["registration"] == digest(transfer / "registration.json")
    assert report["previous"] == study.r31["notebook"]
    lock = read(transfer / "freeze.json")
    assert lock["builds"]["r30"] == digest(rounds / "combined/build.json")
    assert lock["builds"]["r31"] == digest(rounds / "paired-controls/build.json")
    for folder, pin in lock["prior_locks"].items():
        assert digest(rounds / folder / "freeze.json") == pin
    return study, lock


def packages(args, study):
    from panel import control_book, digest, read

    new, candidate = comparison["candidate"](args, study)
    books = {role: args.books / f"{role}.ipynb" for role in ("r389", "periodic")}
    books.update(r32=study.book, r33=new, usual=new)
    players = dict(r32=study.player, r33=candidate, r389=study.players["r389"],
                   periodic=study.players["periodic"], usual=candidate)
    assert books["periodic"].read_bytes() == control_book("periodic")
    for role in ("r389", "periodic"):
        assert study.judge.identity(books[role]) == players[role]

    parent = read(args.r32 / "build.json")
    patch = HERE / "restart.patch"
    assert read(args.r33 / "build.json") == dict(
        parent, patches=parent["patches"] | {patch.name: digest(patch)}, previous=parent["notebook"],
        notebook=candidate["notebook"], size=new.stat().st_size, files=candidate["modules"],
    )
    # Verify that applying the one extra patch actually produces the packaged source.
    with TemporaryDirectory() as tmp:
        work = Path(tmp).resolve()
        copyfile(args.r32 / "modules/agent.py", work / "agent.py")
        run(["git", "apply", "--whitespace=error", patch], cwd=work, check=True,
            env=dict(environ, GIT_CEILING_DIRECTORIES=str(work.parent)))
        assert list(work.iterdir()) == [work / "agent.py"]
        assert digest(work / "agent.py") == candidate["modules"]["agent.py"]
    return books, players


def eligible(args, study, lock):
    from panel import DEVELOPMENT, case, inventory, read
    from registry import encoded

    rounds = args.benchmarks / "round-entry"
    first = read(rounds / "one-key/freeze.json")
    second = read(rounds / "score-feedback/freeze.json")
    cases, rejected = inventory(args.cache)
    assert encoded(cases) == first["eligible"] and rejected == first["excluded"]
    assert list(DEVELOPMENT) == first["development"]
    assert encoded({k: v for k, v in cases.items() if k not in second["omitted"]}) == second["pool"]
    assert encoded({k: cases[k] for k in study.plan["names"]}) == lock["eligible"]
    used = set(DEVELOPMENT)
    for plan in (study.known, study.plan):
        for name in plan["names"]:
            assert name not in used
            item = plan["games"][name]
            assert item == dict(case(name, cases[name], 60), order=item["order"])
            used.add(name)
    assert len(used) == 22
    pool = {name: spec for name, spec in cases.items() if name not in used}
    counts = Counter(spec["group"] for spec in pool.values())
    assert counts == {"tap": 14, "hold": 12}
    return pool, sorted(used), dict(sorted(counts.items()))


def freeze(args):
    study, lock = previous(args)
    from panel import DATE, PAGE, SALT, digest
    from registry import encoded

    books, players = packages(args, study)
    assert all(digest(args.cache / name) == pin for name, pin in lock["notices"].items())
    assert sha256(PAGE.encode()).hexdigest() == lock["page"]
    pool, omitted, remaining = eligible(args, study, lock)
    rounds = args.benchmarks / "round-entry"
    paired = "paired-controls/transfer"
    extra = ("paired-controls/familiar.py", "paired-controls/transfer.py", "paired-controls/freeze.py",
             "release-label/compare.py", "tap-response/compare.py")
    inherited = ("practice", "readers", "sdk", "scorer", "bundle", "page", "collection", "git_files",
                 "notices", "fps", "grid", "viewport", "cutoffs", "minimum_consecutive", "relay_below_ms")
    frozen = dict(
        **{key: lock[key] for key in inherited},
        comparison=comparison["COMPARISON"],
        registrations=lock["registrations"] | {paired: digest(rounds / paired / "registration.json")},
        prior_locks=lock["prior_locks"] | {paired: study.plan["freeze"]},
        builds=lock["builds"] | dict(r32=digest(args.r32 / "build.json"), r33=digest(args.r33 / "build.json")),
        code={name: digest(HERE / name) for name in ("freeze.py", "transfer.py", "compare.py", "restart.patch")},
        helpers=lock["helpers"] | {name: digest(rounds / name) for name in extra},
        players=players, omitted=omitted, remaining=remaining, pool=encoded(pool),
        groups=list(GROUPS), per_group=PER_GROUP, count=2 * PER_GROUP,
        selection="Sort each group by SHA-256 of decimal public freeze comment number, colon and game key. "
                  "Take six per group and alternate groups, starting with tap.",
        wording="Three authors with four sentences each. For game i use phrases[i % 3][i // 3], zero based. "
                "Replace the entry sentence once for every role except usual.",
        original=ORIGINAL, order=list(ORDER), rotation="Rotate left one role per game, wrapping after five.",
        date=DATE, salt=SALT, seconds=60, targets=TARGETS,
    )
    return frozen, pool, study, books


def register(pool, lock, comment, phrases):
    from panel import case
    from registry import encoded

    if type(comment) is not int or comment <= 0:
        raise ValueError("Supply the public freeze comment number")
    if not (isinstance(phrases, list) and len(phrases) == 3
            and all(isinstance(author, list) and len(author) == 4 for author in phrases)):
        raise ValueError("Expected three authors with four phrases each")
    lines = [text for author in phrases for text in author]
    if not all(isinstance(text, str) and text.strip() and text.isprintable() for text in lines):
        raise ValueError("Each phrase must be a nonempty line of plain text")
    if len(set(lines)) != len(lines):
        raise ValueError("Expected twelve distinct phrases")

    draws = []
    for group in GROUPS:
        names = [key for key, spec in pool.items() if spec["group"] == group]
        ranked = sorted(names, key=lambda key: sha256(f"{comment}:{key}".encode()).digest())
        draws.append(ranked[:PER_GROUP])
    selected = [name for pair in zip(*draws, strict=True) for name in pair]
    assert len(set(selected)) == len(lines)
    games = {}
    for index, name in enumerate(selected):
        item = case(name, pool[name], 60)
        usual = item["registry"]["controls"]
        assert usual.startswith(f"Space is the only button. {ORIGINAL}\n")
        sentence, author = divmod(index, 3)
        phrase = phrases[author][sentence]
        item["registry"]["controls"] = usual.replace(ORIGINAL, phrase, 1)
        offset = index % len(ORDER)
        item.update(usual_controls=usual, author=author + 1, sentence=sentence + 1,
                    order=list(ORDER[offset:] + ORDER[:offset]))
        games[name] = item
    return dict(freeze=lock, comment=comment, phrases=phrases, phrases_sha256=encoded(phrases),
                names=selected, games=games, targets=TARGETS)
