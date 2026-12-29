"""Reconcile a complete 114-game tour, starting every changed game from frame zero."""
from argparse import ArgumentParser, Namespace
from contextlib import contextmanager
from pathlib import Path
from runpy import run_path
from shutil import move
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "printed-zero"))
import fields
from fields import digest, read, recordings, scores, tour


BASE = fields.CANDIDATE
CANDIDATE = "0a3ab29b535d622ed94acdaca264efacff43e8151bbcf872ff370ec4441bc875"
BUILD = "1cc3b4bc9b71a718c41cb79372c465a041e354ec43b480b9b3a3e7a3041b51b3"


@contextmanager
def players(args):
    """Verify both packaging chains before the first request and after the last."""
    assert digest(args.release / "build.json") == BUILD
    candidate = read(args.release / "build.json")
    assert digest(args.current) == CANDIDATE == candidate["notebook"]
    assert digest(args.notebook) == BASE == candidate["previous"]
    candidate["helpers"] = sorted(read(args.release / "retention.json")["native"])
    assert len(candidate["helpers"]) == 8
    prior = Namespace(**vars(args))
    prior.release = args.benchmarks / "round-entry/printed-zero"
    with fields.players(prior) as ctx, TemporaryDirectory() as tmp:
        server = run_path(str(args.benchmarks / "submission-output/episode-boundaries/rehearse.py"))["server"]
        folder = Path(tmp) / "r27"
        with server(args.source, args.kit, args.current, folder) as (client, _):
            tour.installed(folder, args.current, candidate)
            yield {**ctx, "players": {**ctx["players"], "r27": (client, args.current, candidate)}}
            tour.installed(folder, args.current, candidate)


def load_recording(ctx, folder, archive, reference, known, case, role):
    assert digest(archive) == reference["sha256"]
    assert archive.stat().st_size == reference["archive_bytes"]
    recordings.restore(ctx["schema"], archive, known, folder)
    _, book, build = ctx["players"][role]
    return tour.measure(ctx, folder, case, digest(book), build["files"]["agent.py"])


def baseline(ctx, root, source, plan, case, group, game, scratch):
    """Use revision 24's cameras and the three verified changes in 25 and 26."""
    cards = ctx["archive"]["cards"](source, game)
    known = recordings.recorded(ctx["schema"], source, game, cards, scratch)
    directory = root / "games" / group / game
    original = read(source / "results.json")["games"][game]
    row = scores.check_game(directory, group, game, original)
    result = row["players"]["r24"]
    role = result["camera"]
    if role in cards:
        folder = scratch / "pairs" / (game + "-" + role)
        grade = tour.measure(ctx, folder, case, plan["books"][role], plan["agents"][role]["agent.py"], cards[role])
    else:
        folder = scratch / role
        grade = load_recording(ctx, folder, directory / (role + ".tar.xz"),
                               row["added"][role], known, case, role)
    assert all(grade[0][k] == v for k, v in result.items() if k != "camera")
    pin = digest(directory / "result.json")
    update = None
    if game == "runner":
        update, patch = ctx["study"] / "jump-label/runners" / group, "r25"
    if game == "field":
        update, patch = ctx["study"] / "printed-zero/fields" / group, "r26"
    if update:
        report = read(update / "result.json")
        assert report["registration"] == tour.REGISTRATION and report["comparison"] == pin
        assert report["group"] == group and report["title"] == row["title"]
        assert report["candidate"] == digest(ctx["players"][patch][1])
        if report["added"]:
            if game == "field":
                fields.include_pictures(known, folder)
            folder = scratch / patch
            new = load_recording(ctx, folder, update / (patch + ".tar.xz"),
                                 report["added"], known, case, patch)
            assert new[0]["browser"] == grade[0]["browser"]
            comparison = tour.compare(grade, new)
            assert all(report["pictures"][k] == value for k, value in comparison.items())
            grade, role = new, patch
            pin = digest(update / "result.json")
        assert all(grade[0][k] == v for k, v in report["players"][patch].items())
    fields.include_pictures(known, folder)
    return folder, grade, role, pin, known


def matched(client, ctx, path, camera, grade):
    check = tour.probe(client, path, ctx["readers"][1])
    assert check["turns"] == 149 and check["change"] is None, (camera, check)
    assert check["requests"] == grade[0]["ordered_requests"]
    return dict(camera=camera, **check)


def compare(args, ctx, group, game, source, plan, scratch, target, verify):
    case = plan["cases"][game]
    prior, old, camera, pin, known = baseline(ctx, args.registration.parent, source, plan, case,
                                              group, game, scratch)
    first = matched(ctx["players"]["r26"][0], ctx, prior, camera, old)
    player = ctx["players"]["r27"][0]
    probe = tour.probe(player, prior, ctx["readers"][1])
    attempts = [dict(camera=camera, **probe)]
    storage = None
    destination = target / "result.json"
    expected = read(destination) if verify else None
    current = old
    if probe["change"]:
        result = scratch / "r27"
        archive = target / "r27.tar.xz"
        if verify:
            storage = expected["added"]
            current = load_recording(ctx, result, archive, storage, known, case, "r27")
        else:
            print("Changed", group, game, "frame", probe["change"]["frame"], flush=True)
            tour.live(args, ctx, case, "r27", result, prior)
            agent = ctx["players"]["r27"][2]["files"]["agent.py"]
            current = tour.measure(ctx, result, case, CANDIDATE, agent)
            storage = recordings.pack(ctx["schema"], ctx["archive"]["write"], result, known, archive)
        assert old[0]["browser"] == current[0]["browser"]
        assert probe["change"]["actual"] == current[2][probe["turns"] - 1]
        attempts.append(matched(player, ctx, result, "r27", current))
    else:
        assert probe["turns"] == 149 and probe["requests"] == old[0]["ordered_requests"]
    same = tour.compare(old, current)
    assert same["first_change"] == (probe["change"] or {}).get("frame")
    keep = ["score", "calls", "entry_frame", "first_point_frame", "ordered_requests", "relay_ms"]
    if storage:
        keep.extend(("launch_request", "launch_receipt", "release_frame", "events", "evidence"))
    grades = {role: {k: grade[0][k] for k in keep} for role, grade in (("r26", old), ("r27", current))}
    report = dict(registration=tour.REGISTRATION, source=pin, baseline=BASE, candidate=CANDIDATE,
                  group=group, game=game, title=case["registry"]["title"], players=grades, pictures=same,
                  attempts=dict(r26=[first], r27=attempts), added=storage)
    if verify:
        if tour.clean_report(report) != tour.clean_report(expected):
            raise ValueError(f"Changed replay for {group}/{game}")
    else:
        ctx["driver"]["save"](destination, report)
    print(group, game, old[0]["score"], current[0]["score"], same["first_change"],
          attempts[-1]["timing"]["max_ms"], flush=True)


def run_game(args, ctx, group, game, source, plan):
    parent = args.output / "games" / group
    target = parent / game
    with TemporaryDirectory() as tmp:
        scratch = Path(tmp).resolve()
        # Recheck previously finished games on a resumed run. Never replace
        # the first recording with a later one.
        if args.command == "verify" or target.exists():
            return compare(args, ctx, group, game, source, plan, scratch, target, True)
        parent.mkdir(exist_ok=True, parents=True)
        with TemporaryDirectory(dir=parent) as staging:
            stage = Path(staging) / game
            stage.mkdir()
            try:
                compare(args, ctx, group, game, source, plan, scratch, stage, False)
                stage.rename(target)
            except BaseException:
                failure = args.output / "failures" / f"{group}-{game}-{scratch.name}"
                failure.parent.mkdir(exist_ok=True)
                for item in (scratch / "r27", scratch / "r27.log"):
                    if item.exists():
                        move(item, stage / item.name)
                stage.rename(failure)
                raise


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("command", choices=("play", "verify"))
    for name in ("release", "before", "notebook", "current"):
        cli.add_argument(name, type=lambda p: Path(p).resolve())
    cli.add_argument("--sets", nargs="+")
    args = tour.options(cli)
    with players(args) as ctx:
        groups = args.sets or list(ctx["plan"]["sets"])
        assert set(groups) <= ctx["plan"]["sets"].keys() and len(groups) == len(set(groups))
        for group in groups:
            source, plan = tour.prepare_set(ctx, group)
            for game in tour.GAMES:
                run_game(args, ctx, group, game, source, plan)
        print("Finished", args.command, len(groups) * len(tour.GAMES), flush=True)


if __name__ == "__main__":
    main()
