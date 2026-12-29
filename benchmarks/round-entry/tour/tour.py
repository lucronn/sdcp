"""Compare two downloaded GGA servers with the scored player on the 114 registered games."""
from argparse import ArgumentParser
from contextlib import ExitStack, contextmanager
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
from runpy import run_path
from shutil import copyfile, move
from subprocess import run, STDOUT
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from register import BUILDS, GAMES, RANKED, digest, read
import recordings


REGISTRATION = "cd45f7cd404443637532b219339be9ab33db5b6f96b4ee3fd4f6512c3fbbde60"
DOWNLOADS = {
    "r19": "c5fb0b764fd28d1dbe0cb58db8113eb0bd4e22411d12a8e8043d1e9fbd2b25bf",
    "r24": "3d0e4d68c8e745e18ffbd69b673bd9f6272a16d0151f927b707736830688cc8c",
}


def returned(book, target, original, expected):
    """A public rebuild can reproduce the exact JSON bytes Kaggle returned."""
    if digest(book) == expected:
        return book
    assert digest(book) == original
    document = read(book)
    for cell in document["cells"]:
        cell["source"] = "".join(cell["source"])
    target.write_bytes(json.dumps(document, separators=(",", ":"), ensure_ascii=False).encode())
    assert digest(target) == expected
    return target


def installed(folder, book, build):
    assert read(folder / "listening.json")["notebook_sha256"] == digest(book)
    assert all(digest(folder / path) == pin for path, pin in build["files"].items())
    assert len(build["files"]) == 34
    assert {p.name for p in folder.glob("*_v1.so")} == set(build["helpers"])


@contextmanager
def session(args):
    """Start each notebook once. The SDK clock resets at the start of each camera."""
    assert digest(args.registration) == REGISTRATION
    plan = read(args.registration)
    assert plan["books"]["ranked"] == RANKED
    assert digest(args.source / "practice_notebook.py") == plan["practice"]
    for root, inventory in ((args.kit, plan["sdk"]), (args.benchmarks, plan["readers"])):
        for file, pin in inventory.items():
            assert digest(root / file) == pin, file
    sys.path[:0] = [str(args.kit), str(args.source)]
    study = args.benchmarks / "round-entry"
    server = run_path(str(args.benchmarks / "submission-output/episode-boundaries/rehearse.py"))
    stage_runner = run_path(str(study / "independent/prepare.py"))["runner"]
    archive = run_path(str(study / "rematches/cameras.py"))
    with TemporaryDirectory() as tmp, ExitStack() as running:
        work = Path(tmp).resolve()
        engine = work / "engine"
        driver = stage_runner(args.benchmarks, study / "contrast-checks/build.json", engine)
        (engine / "games").mkdir()
        judge = run_path(str(engine / "grade.py"))
        schema = run_path(str(engine / "archive.py"))
        readers = judge["readers"](args.benchmarks, args.kit)
        players = {}
        for role, release in BUILDS.items():
            root = study / release
            build = read(root / "build.json")
            assert build["notebook"] == plan["books"][role]
            build["helpers"] = sorted(read(root / "retention.json")["native"])
            assert len(build["helpers"]) == 8
            book = returned(getattr(args, role), work / (role + ".ipynb"), build["notebook"], DOWNLOADS[role])
            folder = work / role
            client, _ = running.enter_context(server["server"](args.source, args.kit, book, folder))
            installed(folder, book, build)
            players[role] = (client, book, build)
        yield dict(plan=plan, study=study, engine=engine, driver=driver, judge=judge,
                   schema=schema, readers=readers, archive=archive, players=players)
        for role, (_, book, build) in players.items():
            installed(work / role, book, build)


def probe(client, folder, camera):
    """Stop at the first different command. A prefix cannot supply a score."""
    from gga.protocol import validate
    from kaggle_evaluation.gga_gateway import _parse_action

    wires = sha256()
    times = []
    change = None
    stream = camera(folder, 149, client.serialize_request)
    for index, (turn, ctx, obs, _, request) in enumerate(stream, 1):
        frame = index * 4
        assert obs["frame"] == turn["frame"] == frame and obs["elapsed_s"] == frame / 20
        assert (obs["info"]["width"], obs["info"]["height"]) == (640, 400)
        assert not {"game", "title", "game_id", "genre"}.intersection(obs["info"])
        if index == 1:
            assert not obs["last_action"] and not obs["program"]
        wires.update(bytes.fromhex(ctx["wire_sha256"]))
        start = perf_counter_ns()
        reply = client.send("predict", request)
        elapsed = perf_counter_ns() - start
        times.append(elapsed)
        if (not isinstance(reply, dict) or not isinstance(reply.get("tool"), str)
                or not isinstance(reply.get("params"), dict) or (reply.get("meta") or {}).get("error")):
            raise RuntimeError(f"Failed callback at {folder.name} frame {frame}")
        tool, params = _parse_action(reply)
        actual = [tool, validate(tool, params, 640, 400)]
        recorded = [turn["tool"], turn["params"]]
        if actual != recorded:
            change = dict(frame=frame, expected=recorded, actual=actual)
            break
    if change is None and len(times) != 149:
        raise ValueError("Incomplete matched camera")
    return dict(requests=wires.hexdigest(), turns=len(times), change=change,
                timing=dict(max_ms=round(max(times) / 1e6, 3), total_ms=round(sum(times) / 1e6, 3),
                            at_least_200_ms=sum(t >= 200_000_000 for t in times)))


def live(args, ctx, case, role, folder, previous):
    """Run a new headless SDK episode with its original kit, date, salt and brief."""
    _, book, build = ctx["players"][role]
    root = folder.parent
    kit = root / ("kit-" + role)
    ctx["driver"]["staged_kit"](args.kit, kit, case)
    script = args.benchmarks / ctx["driver"]["RECORDER"]
    command = [sys.executable, "-I", "-B", script, args.source, kit, book, folder, case["game"],
               "--minutes", "0.5", "--day", case["date"], "--seed-salt", case["salt"],
               "--reuse-camera", previous / "pictures"]
    with (root / (role + ".log")).open("xb") as log:
        run(command, stdout=log, stderr=STDOUT, check=True)
    installed(folder / "notebook", book, build)


def measure(ctx, folder, case, notebook, agent, original=None):
    card, images, actions = ctx["judge"]["measure"](folder, case, notebook, agent, ctx["readers"])
    if original is not None and original != card:
        raise ValueError(f"Changed camera grade for {folder.name}")
    assert len(actions) == card["steps"] == 149 and len(images) == 596
    assert card["receipts"] == 148 and card["relay_ms"]["maximum"] < 200
    return card, images, actions


def compare(left, right):
    _, before, previous = left
    _, after, current = right
    moves = zip(previous, current, strict=True)
    first = next((4 * i for i, (a, b) in enumerate(moves, 1) if a != b), None)
    prefix = first or len(before)
    if before[:prefix] != after[:prefix]:
        raise ValueError("Different pictures before the first different decision")
    return dict(first_change=first, common_pictures=prefix)


def prepare_set(ctx, group):
    spec = ctx["plan"]["sets"][group]
    source = ctx["study"] / group / "rematch"
    for file, pin in spec["files"].items():
        assert digest(source / file) == pin, (group, file)
    plan = read(source / "registration.json")
    for name in ("grade.py", "archive.py", "scoring.py"):
        assert digest(ctx["engine"] / name) == plan["files"][name]
    fixtures = ctx["study"] / spec["fixtures"] / "independent/games"
    for game in GAMES:
        for ext in (".html", ".json"):
            name = game + ext
            copyfile(fixtures / name, ctx["engine"] / "games" / name)
        assert ctx["driver"]["case_for"](game) == plan["cases"][game]
    return source, plan

def clean_report(record):
    """Compare all replay evidence except the new local wall-clock readings."""
    return {**record, "attempts": {
        role: [{key: value for key, value in check.items() if key != "timing"} for check in checks]
        for role, checks in record["attempts"].items()
    }}


def episode(args, ctx, group, source, plan, game, scratch, output):
    case = plan["cases"][game]
    cards = ctx["archive"]["cards"](source, game)
    known = recordings.recorded(ctx["schema"], source, game, cards, scratch)
    folders = {role: scratch / "pairs" / f"{game}-{role}" for role in plan["books"]}
    grades = {}
    attempts = {}
    selected = {"ranked": "ranked"}
    added = {}
    label = f"{group}/{game}"
    expected = read(output / "result.json") if args.command == "verify" else None

    def grade(camera):
        if camera not in grades:
            if camera in cards:
                player = plan["books"][camera]
                module = plan["agents"][camera]["agent.py"]
            else:
                player = DOWNLOADS[camera]
                module = ctx["players"][camera][2]["files"]["agent.py"]
            grades[camera] = measure(ctx, folders[camera], case, player, module, cards.get(camera))
        return grades[camera]

    def matches(role, camera):
        client = ctx["players"][role][0]
        attempt = probe(client, folders[camera], ctx["readers"][1])
        attempts[role].append(dict(camera=camera, **attempt))
        if attempt["change"] is not None:
            return False
        card = grade(camera)[0]
        assert attempt["turns"] == 149 and attempt["requests"] == card["ordered_requests"]
        return True

    grade("ranked")
    for role in BUILDS:
        attempts[role] = []
        order = (selected.get("r19", "trial"), "trial", "reference", "ranked")
        selected[role] = next((c for c in dict.fromkeys(order) if matches(role, c)), None)
        if selected[role] is not None:
            continue

        folder = scratch / role
        folders[role] = folder
        archive = output / (role + ".tar.xz")
        if expected is None:
            print("Live", label, role, flush=True)
            live(args, ctx, case, role, folder, folders["trial"])
        else:
            storage = expected["added"][role]
            assert archive.stat().st_size == storage["archive_bytes"] and digest(archive) == storage["sha256"]
            recordings.restore(ctx["schema"], archive, known, folder)
            added[role] = storage
        if not matches(role, role):
            raise ValueError(f"Player failed to reproduce its own run in {label} for {role}")
        selected[role] = role
        if expected is None:
            added[role] = recordings.pack(ctx["schema"], ctx["archive"]["write"], folder, known, archive)

    players = {}
    assert len({grade(c)[0]["browser"] for c in selected.values()}) == 1
    for role, camera in selected.items():
        card = grade(camera)[0]
        fields = ("active", "entry_frame", "first_point_frame", "score", "calls", "ordered_requests")
        players[role] = dict(camera=camera, **{key: card[key] for key in fields})
        if camera == role and role in added:
            added[role] = dict(added[role], evidence=card["evidence"], events=card["events"],
                               relay_ms=card["relay_ms"])
    pairs = {a + "-" + b: compare(grade(selected[a]), grade(selected[b]))
             for a, b in combinations(selected, 2)}
    report = dict(registration=REGISTRATION, group=group, game=game, title=case["registry"]["title"],
                  players=players, comparisons=pairs, attempts=attempts, added=added)
    if expected is not None:
        if clean_report(report) != clean_report(expected):
            raise ValueError(f"Different replay at {label}")
    else:
        ctx["driver"]["save"](output / "result.json", report)
    print(label, [p["score"] for p in players.values()], list(selected.values()), flush=True)
    return report


def run_game(args, ctx, group, source, plan, game):
    root = args.output / "games" / group
    destination = root / game
    if args.command == "play" and destination.exists():
        previous = read(destination / "result.json")
        assert (previous["registration"], previous["group"], previous["game"]) == (REGISTRATION, group, game)
        assert set(previous["players"]) == {"ranked", *BUILDS}
        for role, data in previous["added"].items():
            assert digest(destination / (role + ".tar.xz")) == data["sha256"]
        print("Recorded", group, game, flush=True)
        return
    with TemporaryDirectory() as work:
        scratch = Path(work).resolve()
        if args.command == "verify":
            return episode(args, ctx, group, source, plan, game, scratch, destination)
        root.mkdir(exist_ok=True, parents=True)
        with TemporaryDirectory(dir=root) as temp:
            stage = Path(temp) / game
            stage.mkdir()
            try:
                report = episode(args, ctx, group, source, plan, game, scratch, stage)
                stage.rename(destination)
                return report
            except BaseException:
                for role in BUILDS:
                    for path in (scratch / role, scratch / (role + ".log")):
                        if path.exists():
                            move(path, stage / path.name)
                failure = args.output / "failures"
                failure.mkdir(exist_ok=True)
                stage.rename(failure / (group + "-" + game + "-" + scratch.name))
                raise


def options(parser):
    for name in ("benchmarks", "kit", "source", "r19", "r24", "registration", "output"):
        parser.add_argument(name, type=lambda p: Path(p).resolve())
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Use python -I -B with assertions enabled")
    return parser.parse_args()


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("play", "verify"))
    parser.add_argument("--sets", nargs="+")
    parser.add_argument("--games", nargs="+", choices=GAMES)
    args = options(parser)
    total = 0
    with session(args) as ctx:
        for group in args.sets or ctx["plan"]["sets"]:
            source, plan = prepare_set(ctx, group)
            for game in args.games or GAMES:
                run_game(args, ctx, group, source, plan, game)
                total += 1
    print("Finished", args.command, total, "games", flush=True)


if __name__ == "__main__":
    main()
