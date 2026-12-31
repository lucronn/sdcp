"""Check an installed player against a prior recording, stopping play at the first difference."""
from argparse import ArgumentParser
from hashlib import file_digest, sha256
import json
from pathlib import Path
from runpy import run_path
from shutil import copyfile
import sys
from tempfile import TemporaryDirectory
import subprocess


def digest(path):
    with path.open("rb") as source:
        return file_digest(source, "sha256").hexdigest()


def native_reader(args, folder):
    # Use the same compiled image and change readers the installed player uses in play.
    book = args.build / "sdcp-contest.ipynb"
    assert digest(book) == args.pin
    cell = "".join(json.loads(book.read_bytes())["cells"][34]["source"])
    decoder = sha256(cell.encode()).hexdigest()
    assert decoder == "b9c3fe4042440c60b206e1ce095e720a28750702288ffa88fce69812fd579cb2"
    verify = run_path(str(args.benchmarks / "round-entry/late-road-reply/test_late.py"))["check_install"]
    verify(book, args.build / "modules")
    for name in ("jpeg_rows.py", "change_scan.py"):
        copyfile(args.build / "modules" / name, folder / name)
    subprocess.run([sys.executable, "-I", "-B", "-c", cell], cwd=folder,
                   check=True, stdout=subprocess.PIPE, timeout=60)
    sys.path.insert(0, str(folder))
    import change_scan
    import jpeg_rows
    assert jpeg_rows._decoder() is not None and change_scan.rgb_reader() is not None
    return decoder


def check(args, folder):
    decoder = {} if args.plain else {"decoder": native_reader(args, folder)}
    bench = args.benchmarks
    run_path(str(bench / "round-entry/single-opening/opening.py"))["installed"](args)
    sys.path.insert(0, str(bench / "maze-flower-approach/shared-arrow/ten-minutes"))
    import agent
    from camera_stream import frames
    from gga.protocol import Observation, tools

    assert agent.np is not None
    if args.plain:
        import jpeg_rows
        assert jpeg_rows._decoder() is None
    report = json.loads(args.report.read_bytes())
    duration = report["seconds"]
    assert duration in (240, 600)
    assert report["replayed"] == report["pictures"] == duration * 5 - 1
    assert report["missing"] == report["errors"] == report["refused"] == report["dropped"] == 0
    for name in ("decisions.zst", "turns.jsonl", "practice.json"):
        assert digest(args.recording / name) == report["files"][name]
    rows = list(map(json.loads, (args.recording / "turns.jsonl").read_bytes().splitlines()))
    assert len(rows) == report["replayed"]
    registry = json.loads((args.kit / "games.json").read_bytes())["games"]["blarglike"]
    info = {key: registry[key] for key in ("description", "controls", "title", "genre")}
    info.update(game_id="blarglike", width=1600, height=1000, fps=20, grid_frames=4)
    player = agent.Agent()
    catalog = tools(1600, 1000)
    first = None
    same = 0
    for i, (row, jpeg) in enumerate(frames(args.recording / "decisions.zst", rows)):
        assert row["frame"] == 4 * (i + 1)
        if first:
            continue  # Verify all JPEGs, but the old player's later actions no longer apply.
        info["remaining_s"] = round(duration - row["seconds"], 2)
        obs = Observation(image=jpeg, frame=row["frame"], elapsed_s=row["seconds"],
                          last_action=row["previous"], info=info)
        reply = player.step(obs, catalog)
        assert not reply.meta.get("error")
        if (reply.tool, reply.params) == (row["tool"], row["params"]):
            same += 1
        else:
            first = dict(same=i, frame=row["frame"], image=row["image_sha256"],
                         original=[row["tool"], row["params"]], candidate=[reply.tool, reply.params])
    return dict(source=report["notebook"], notebook=args.pin, report=digest(args.report),
                same=same, pictures=len(rows), first=first, **decoder)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("benchmarks", "kit", "build", "recording", "report"):
        cli.add_argument(key, type=lambda name: Path(name).resolve())
    cli.add_argument("pin")
    cli.add_argument("--plain", action="store_true", help="Measure the Python-only fallback separately")
    assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode
    with TemporaryDirectory() as temp:
        print(json.dumps(check(cli.parse_args(), Path(temp)), indent=2))
