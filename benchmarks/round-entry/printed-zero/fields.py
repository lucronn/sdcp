"""Check a printed-zero reader against all 19 registered practice cameras."""
from argparse import ArgumentParser, Namespace
from contextlib import contextmanager
from pathlib import Path
from runpy import run_path
from shutil import move
import sys
from tempfile import TemporaryDirectory


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tour"))
import recordings
import scores
import tour
from tour import digest, read


CANDIDATE = "b2521430c1c5c5d7f80f417cb5c94565110d65a7c7a4ffb9008dca65fd390884"
BUILD = "477fa98ea4d3070c7192e96ffc0e7064cedb6247c8526b1f2b1b92b828b021b3"
BASE = "08902042881f9fe1a0fea7072a4054d6b7a36ef5c5459c5b2a0bd2e6bc562855"
AFFECTED = ("transfer", "meaning")


@contextmanager
def players(args):
    manifest = args.release / "build.json"
    assert digest(manifest) == BUILD
    build = read(manifest)
    assert digest(args.notebook) == build["notebook"] == CANDIDATE
    build["helpers"] = sorted(read(args.release / "retention.json")["native"])
    assert len(build["helpers"]) == 8
    study = args.benchmarks / "round-entry"
    prior = Namespace(**vars(args))
    prior.release = study / "jump-label"
    prior.notebook = args.before
    assert digest(prior.notebook) == BASE
    session = run_path(str(prior.release / "runners.py"))["players"]
    with session(prior) as ctx, TemporaryDirectory() as tmp:
        server = run_path(str(args.benchmarks / "submission-output/episode-boundaries/rehearse.py"))["server"]
        path = Path(tmp) / "r26"
        with server(args.source, args.kit, args.notebook, path) as (client, _):
            tour.installed(path, args.notebook, build)
            yield {**ctx, "players": {**ctx["players"], "r26": (client, args.notebook, build)}}
            tour.installed(path, args.notebook, build)


def include_pictures(known, folder):
    """Share exact images from the later tour as well as the original rematch."""
    for image in (folder / "pictures").glob("*.jpg"):
        known.setdefault(image.name, image)


def previous(ctx, root, known, scratch, plan, case, cards, group):
    """Regrade the archived trajectory and verify that revision 25 reproduces it."""
    location = root / "games" / group / "field"
    original = read(ctx["study"] / group / "rematch/results.json")["games"]["field"]
    row = scores.check_game(location, group, "field", original)
    summary = row["players"]["r24"]
    camera = summary["camera"]
    if camera in cards:
        folder = scratch / "pairs" / ("field-" + camera)
        notebook = plan["books"][camera]
        agent = plan["agents"][camera]["agent.py"]
    else:
        folder = scratch / camera
        recordings.restore(ctx["schema"], location / (camera + ".tar.xz"), known, folder)
        _, book, build = ctx["players"][camera]
        notebook, agent = digest(book), build["files"]["agent.py"]
    grade = tour.measure(ctx, folder, case, notebook, agent, cards.get(camera))
    assert all(grade[0][key] == value for key, value in summary.items() if key != "camera")
    check = tour.probe(ctx["players"]["r25"][0], folder, ctx["readers"][1])
    assert check["change"] is None and check["requests"] == summary["ordered_requests"]
    include_pictures(known, folder)
    return folder, grade, check, row


def compare(args, ctx, group, scratch, output):
    source, plan = tour.prepare_set(ctx, group)
    case = plan["cases"]["field"]
    cards = ctx["archive"]["cards"](source, "field")
    known = recordings.recorded(ctx["schema"], source, "field", cards, scratch)
    root = args.registration.parent
    prior, old, check, row = previous(ctx, root, known, scratch, plan, case, cards, group)
    client, book, build = ctx["players"]["r26"]
    initial = tour.probe(client, prior, ctx["readers"][1])
    starting = row["players"]["r24"]["camera"]
    probes = [dict(camera=starting, **initial)]
    output_file = output / "result.json"
    expected = read(output_file) if args.command == "verify" else None
    storage = None
    current = old
    folder = prior
    if group in AFFECTED or initial["change"]:
        folder = scratch / "r26"
        archive = output / "r26.tar.xz"
        if expected is None:
            print("Live", group, flush=True)
            tour.live(args, ctx, case, "r26", folder, prior)
        else:
            storage = expected["added"]
            assert digest(archive) == storage["sha256"] and archive.stat().st_size == storage["archive_bytes"]
            recordings.restore(ctx["schema"], archive, known, folder)
        current = tour.measure(ctx, folder, case, digest(book), build["files"]["agent.py"])
        assert current[0]["browser"] == old[0]["browser"]
        probes.append(dict(camera="r26", **tour.probe(client, folder, ctx["readers"][1])))
        if expected is None:
            storage = recordings.pack(ctx["schema"], ctx["archive"]["write"], folder, known, archive)
    last = probes[-1]
    assert last["change"] is None and last["requests"] == current[0]["ordered_requests"]
    pair = tour.compare(old, current)
    assert pair["first_change"] == (initial["change"] or {}).get("frame")
    if initial["change"]:
        index = initial["turns"] - 1
        assert initial["change"]["actual"] == current[2][index]
    detail = ("launch_request", "launch_receipt", "entry_frame", "release_frame",
              "score", "first_point_frame", "calls", "events", "ordered_requests", "relay_ms", "evidence")
    results = {role: {key: grade[0][key] for key in detail} for role, grade in (("r25", old), ("r26", current))}
    report = dict(registration=tour.REGISTRATION, baseline=BASE, candidate=CANDIDATE,
                  group=group, title=row["title"],
                  comparison=digest(root / "games" / group / "field/result.json"), players=results,
                  pictures=pair, attempts=dict(r25=[dict(camera=starting, **check)], r26=probes), added=storage)
    if group in AFFECTED:
        # Export the original JPEGs so the first decision and final counts
        # can be read without restoring a full game.
        report["photos"] = {}
        for name, origin, images, tick in (("clue", prior, old[1], 28), ("r25", prior, old[1], 596),
                                           ("r26", folder, current[1], 596)):
            pin = images[tick - 1]
            image = output / (name + ".jpg")
            if expected is None:
                data = (origin / "pictures" / (pin + ".jpg")).read_bytes()
                recordings.check_jpeg(pin + ".jpg", data)
                with image.open("xb") as f:
                    f.write(data)
            assert digest(image) == pin
            report["photos"][name] = pin
    if expected is None:
        ctx["driver"]["save"](output_file, report)
    elif tour.clean_report(report) != tour.clean_report(expected):
        raise ValueError(f"Changed replay at {group}")
    print(group, row["title"], old[0]["score"], current[0]["score"], pair["first_change"], flush=True)


def run_group(args, ctx, group):
    root = args.output / "fields"
    path = root / group
    with TemporaryDirectory() as tmp:
        scratch = Path(tmp).resolve()
        if args.command == "verify":
            compare(args, ctx, group, scratch, path)
            return
        root.mkdir(exist_ok=True, parents=True)
        if path.exists():
            raise FileExistsError(path)
        with TemporaryDirectory(dir=root) as stage:
            output = Path(stage) / group
            output.mkdir()
            try:
                compare(args, ctx, group, scratch, output)
                output.rename(path)
            except BaseException:
                for item in (scratch / "r26", scratch / "r26.log"):
                    if item.exists():
                        move(item, output / item.name)
                failure = args.output / "failures"
                failure.mkdir(exist_ok=True)
                output.rename(failure / (group + "-" + scratch.name))
                raise


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("play", "verify"))
    parser.add_argument("release", type=lambda p: Path(p).resolve())
    parser.add_argument("before", type=lambda p: Path(p).resolve())
    parser.add_argument("notebook", type=lambda p: Path(p).resolve())
    parser.add_argument("--sets", nargs="+")
    args = tour.options(parser)
    with players(args) as ctx:
        groups = args.sets or list(ctx["plan"]["sets"])
        assert set(groups) <= ctx["plan"]["sets"].keys() and len(groups) == len(set(groups))
        for group in groups:
            run_group(args, ctx, group)
        print("Finished", args.command, len(groups), "fields", flush=True)


if __name__ == "__main__":
    main()
