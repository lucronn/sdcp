"""Record a registered one-tap omission using the original offline practice gateway."""
from argparse import ArgumentParser
import fcntl
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
from shutil import rmtree
from subprocess import CalledProcessError
import sys
import tarfile
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import study


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def reference(args, registered):
    """Read only the original timer's two ledgers from the pinned public archive."""
    source = args.benchmarks / "round-entry" / registered["panel"] / "games" / args.game
    result, pictures = source / "result.json", source / "pictures.tar.xz"
    assert digest(result) == registered["result"] and digest(pictures) == registered["archive"]
    actor = read(result)["players"]["periodic"]
    assert actor["seed"] == registered["seed"]
    files = {}
    with tarfile.open(pictures, "r|xz") as archive:
        for entry in archive:
            if entry.name in ("periodic/turns.jsonl", "periodic/pictures.json"):
                name = entry.name.split("/")[1]
                assert entry.isfile() and name not in files
                data = archive.extractfile(entry).read()
                assert sha256(data).hexdigest() == actor["evidence"][name]
                files[name] = data
                if len(files) == 2:
                    break
    turns = [json.loads(line) for line in files["turns.jsonl"].splitlines()]
    assert len(turns) == 299
    for frame, turn in zip(range(4, 1200, 4), turns, strict=True):
        assert turn["frame"] == frame and action(turn["tool"], turn["params"]) == (100 if frame % 8 == 4 else 0)
    keys = [key for row in json.loads(files["pictures.json"]) for _, key in row["recent"]]
    assert len(keys) == 1196
    return actor["browser"], keys[:args.frame + 4]


def action(tool, params):
    if tool == "skip" and params == {}:
        return 0
    if tool == "press_key" and params in ({"key": "Space"}, {"key": "Space", "hold_ms": 100}):
        return 100
    raise ValueError("Unexpected physical command in a fixed timer schedule")


def checked(judge, folder, case, player, frame, original):
    card, views, moves = judge.measure(folder, case, "omit", player)
    browser, prefix = original
    assert (card["steps"], card["receipts"], card["pictures"]) == (299, 298, 1196)
    if card["browser"] != browser or views[:frame + 4] != prefix:
        raise ValueError("Browser or camera differs before delivery of the omitted tap")
    for tick, (tool, params) in zip(range(4, 1200, 4), moves, strict=True):
        if action(tool, params) != (100 if tick % 8 == 4 and tick != frame else 0):
            raise ValueError(f"Wrong physical command at frame {tick}")
    return card


def restored(folder, manifest, archive, judge, case, player, frame, original):
    path = folder / "pictures.tar.xz"
    saved = manifest["archive"]
    assert saved["roles"] == 1 and saved["bytes"] == path.stat().st_size and saved["sha256"] == digest(path)
    with TemporaryDirectory(dir=folder.parent) as tmp:
        root = Path(tmp)
        assert archive.restore(path, ["omit"], root) == saved["pictures"]
        assert checked(judge, root / "omit", case, player, frame, original) == manifest["card"]


def capture(args):
    config = study.registration(args.benchmarks)
    freeze = args.freeze_json.read_bytes()
    assert freeze == (json.dumps(config, indent=2) + "\n").encode(), "Freeze differs from the registered experiment"
    registered = config["games"][args.game]
    case = study.case(args.benchmarks, args.game)
    assert case["game"] == args.game and case["seed"] == registered["seed"] and case["source"] == registered["source"]
    assert registered["panel"] == study.panel_name(args.benchmarks, args.game)
    notebook = study.book(args.frame)
    assert sha256(notebook).hexdigest() == config["books"][str(args.frame)]

    one_key = args.benchmarks / "round-entry/one-key"
    sys.path.insert(0, str(one_key))
    from evidence import Recordings
    from match import diagnostic
    from panel import play
    from regrade import Judge
    from registry import save

    runtime = read(one_key / "freeze.json")
    sdk = run_path(str(args.benchmarks / "independent-circuit/circuit.py"))["sdk"]
    assert sdk(args.kit) == runtime["sdk"] and digest(args.source / "practice_notebook.py") == runtime["practice"]
    judge = Judge(args.benchmarks, args.kit, args.cache)
    archive = Recordings(args.benchmarks)
    original = reference(args, registered)
    scratch = args.out / "scratch" / args.game / str(args.frame)
    target = args.out / "games" / args.game / str(args.frame)
    scratch.mkdir(parents=True, exist_ok=True)
    with (scratch / "capture.lock").open("a") as lock, TemporaryDirectory(dir=scratch) as tmp:
        fcntl.flock(lock, fcntl.LOCK_EX)
        book = Path(tmp) / "omit.ipynb"
        book.write_bytes(notebook)
        player = judge.identity(book)
        header = dict(game=args.game, frame=args.frame, freeze=sha256(freeze).hexdigest(), role="omit", player=player)
        if target.exists():
            manifest = read(target / "capture.json")
            assert all(manifest[k] == v for k, v in header.items())
            restored(target, manifest, archive, judge, case, player, args.frame, original)
            print("Verified existing capture", args.game, args.frame, flush=True)
            return
        inputs = scratch / "inputs.json"
        if inputs.exists():
            assert read(inputs) == header, "Scratch attempts belong to a different registration"
        else:
            save(inputs, header)
        failed = []
        trial = 1
        while True:
            invalid = scratch / f"{trial}.invalid.json"
            if invalid.exists():
                failed.append(read(invalid))
                trial += 1
                continue
            log = scratch / f"{trial}.log"
            folder = scratch / str(trial)
            if not (log.exists() or folder.exists()) and failed and not args.retry_invalid:
                raise RuntimeError("Use --retry-invalid to repeat the same registered capture")
            try:
                if not (log.exists() or folder.exists()):
                    print("Starting", args.game, args.frame, "attempt", trial, flush=True)
                    with log.open("x") as output:
                        play(args, case, book, folder, output)
                judge.installed(folder / "notebook", player)
                card = checked(judge, folder, case, player, args.frame, original)
            except (AssertionError, ValueError, KeyError, OSError, CalledProcessError) as exc:
                with log.open("a") as output:
                    print(type(exc).__name__, str(exc), file=output)
                try:
                    record = diagnostic("omit", trial, folder, log, exc, judge)
                except (ValueError, KeyError):
                    record = dict(role="omit", attempt=trial, reason=type(exc).__name__, log=digest(log))
                save(invalid, record)
                raise
            break
        target.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=target.parent) as tmp:
            stage = Path(tmp) / "capture"
            stage.mkdir()
            receipt = archive.pack({"omit": folder}, stage / "pictures.tar.xz")
            manifest = dict(header, card=card, archive=receipt, invalid=failed, attempt=trial)
            restored(stage, manifest, archive, judge, case, player, args.frame, original)
            save(stage / "capture.json", manifest)
            stage.rename(target)
        rmtree(folder)
        print("Verified", args.game, args.frame, receipt["sha256"], flush=True)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for field in ("benchmarks", "kit", "source", "cache", "freeze_json", "out"):
        parser.add_argument(field, type=lambda p: Path(p).resolve())
    parser.add_argument("game")
    parser.add_argument("frame", type=int, choices=(244, 604))
    parser.add_argument("--retry-invalid", action="store_true")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Use python -I -B with assertions enabled")
    capture(parser.parse_args())
