"""Check a frozen runner change against all 19 registered practice cameras."""
from argparse import ArgumentParser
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


CANDIDATE = "08902042881f9fe1a0fea7072a4054d6b7a36ef5c5459c5b2a0bd2e6bc562855"
BUILD = "5312a7fe12f87eb5f0ccab06ace6d9a2e5f9a48a7710e0106647886de3d5f3b7"
AFFECTED = "meaning"


@contextmanager
def players(args):
    manifest = args.release / "build.json"
    assert digest(manifest) == BUILD
    build = read(manifest)
    assert digest(args.notebook) == build["notebook"] == CANDIDATE
    build["helpers"] = sorted(read(args.release / "retention.json")["native"])
    assert len(build["helpers"]) == 8
    with tour.session(args) as ctx, TemporaryDirectory() as tmp:
        server = run_path(str(args.benchmarks / "submission-output/episode-boundaries/rehearse.py"))["server"]
        path = Path(tmp) / "r25"
        with server(args.source, args.kit, args.notebook, path) as (client, _):
            tour.installed(path, args.notebook, build)
            # tour.session owns the two downloaded players.
            yield {**ctx, "players": {**ctx["players"], "r25": (client, args.notebook, build)}}
            tour.installed(path, args.notebook, build)


def previous(ctx, root, known, scratch, plan, case, cards, group):
    """Identify, regrade and reproduce the complete earlier player's camera."""
    location = root / "games" / group / "runner"
    original = read(ctx["study"] / group / "rematch/results.json")["games"]["runner"]
    row = scores.check_game(location, group, "runner", original)
    summary = row["players"]["r24"]
    camera = summary["camera"]
    if camera in cards:
        folder = scratch / "pairs" / ("runner-" + camera)
        notebook = plan["books"][camera]
        agent = plan["agents"][camera]["agent.py"]
    else:
        folder = scratch / camera
        recordings.restore(ctx["schema"], location / (camera + ".tar.xz"), known, folder)
        _, book, build = ctx["players"][camera]
        notebook, agent = digest(book), build["files"]["agent.py"]
    grade = tour.measure(ctx, folder, case, notebook, agent, cards.get(camera))
    assert all(grade[0][key] == value for key, value in summary.items() if key != "camera")
    check = tour.probe(ctx["players"]["r24"][0], folder, ctx["readers"][1])
    assert check["change"] is None and check["requests"] == summary["ordered_requests"]
    return folder, grade, check, row


def compare(args, ctx, group, scratch, output):
    source, plan = tour.prepare_set(ctx, group)
    case = plan["cases"]["runner"]
    cards = ctx["archive"]["cards"](source, "runner")
    known = recordings.recorded(ctx["schema"], source, "runner", cards, scratch)
    root = args.registration.parent
    prior, old, check, row = previous(ctx, root, known, scratch, plan, case, cards, group)
    client, book, build = ctx["players"]["r25"]
    initial = tour.probe(client, prior, ctx["readers"][1])
    starting = row["players"]["r24"]["camera"]
    probes = [dict(camera=starting, **initial)]
    output_file = output / "result.json"
    expected = read(output_file) if args.command == "verify" else None
    storage = None
    current = old
    if group == AFFECTED or initial["change"]:
        folder = scratch / "r25"
        archive = output / "r25.tar.xz"
        if expected is None:
            print("Live", group, flush=True)
            tour.live(args, ctx, case, "r25", folder, prior)
        else:
            storage = expected["added"]
            assert digest(archive) == storage["sha256"] and archive.stat().st_size == storage["archive_bytes"]
            recordings.restore(ctx["schema"], archive, known, folder)
        current = tour.measure(ctx, folder, case, digest(book), build["files"]["agent.py"])
        assert current[0]["browser"] == old[0]["browser"]
        probes.append(dict(camera="r25", **tour.probe(client, folder, ctx["readers"][1])))
        if expected is None:
            storage = recordings.pack(ctx["schema"], ctx["archive"]["write"], folder, known, archive)
    last = probes[-1]
    assert last["change"] is None and last["requests"] == current[0]["ordered_requests"]
    pair = tour.compare(old, current)
    assert pair["first_change"] == (initial["change"] or {}).get("frame")
    if initial["change"]:
        index = initial["turns"] - 1
        assert initial["change"]["actual"] == current[2][index]
    if group == AFFECTED:
        early = tour.measure(ctx, scratch / "pairs/runner-trial", case, plan["books"]["trial"],
                             plan["agents"]["trial"]["agent.py"], cards["trial"])
        pair["revision_4"] = dict(points=early[0]["score"], first=early[0]["events"][0],
                                  against_r24=tour.compare(early, old),
                                  against_r25=tour.compare(early, current))
    detail = ("launch_request", "launch_receipt", "entry_frame", "release_frame",
              "score", "first_point_frame", "calls", "events", "ordered_requests", "relay_ms", "evidence")
    results = {role: {key: grade[0][key] for key in detail} for role, grade in (("r24", old), ("r25", current))}
    report = dict(registration=tour.REGISTRATION, candidate=CANDIDATE, group=group, title=row["title"],
                  comparison=digest(root / "games" / group / "runner/result.json"), players=results,
                  pictures=pair, attempts=dict(r24=[dict(camera=starting, **check)], r25=probes), added=storage)
    if expected is None:
        ctx["driver"]["save"](output_file, report)
    elif tour.clean_report(report) != tour.clean_report(expected):
        raise ValueError(f"Changed replay at {group}")
    print(group, row["title"], old[0]["score"], current[0]["score"], pair["first_change"], flush=True)


def run_group(args, ctx, group):
    root = args.output / "runners"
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
                for item in (scratch / "r25", scratch / "r25.log"):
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
    parser.add_argument("notebook", type=lambda p: Path(p).resolve())
    parser.add_argument("--sets", nargs="+")
    args = tour.options(parser)
    with players(args) as ctx:
        groups = args.sets or list(ctx["plan"]["sets"])
        assert set(groups) <= ctx["plan"]["sets"].keys() and len(groups) == len(set(groups))
        for group in groups:
            run_group(args, ctx, group)
        print("Finished", args.command, len(groups), "runners", flush=True)


if __name__ == "__main__":
    main()
