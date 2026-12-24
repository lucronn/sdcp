"""Verify a paired maze recording while retaining only the full pictures needed for board geometry."""

from argparse import ArgumentParser
from contextlib import nullcontext
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import shutil
import sys
from tempfile import TemporaryDirectory

from audit_pair import HERE, audit
from pack_pair import RECEIPTS, digest, zstd_members
from measure import move, read, rows_by_frame
from camera import read_panel, score_panel


def copy_receipts(archive, work, games, *, members=zstd_members):
    expected = {game + "/" + receipt for game in games for receipt in RECEIPTS}
    remaining = set(expected)
    for game in games:
        (work / game / "decision-pictures").mkdir(parents=True)
    with members(archive) as stream:
        for item in stream:
            name = item.name.removeprefix("./")
            if name in expected:
                if not item.isfile() or name not in remaining:
                    raise ValueError(f"Expected one original receipt at {name}")
                (work / name).write_bytes(stream.extractfile(item).read())
                remaining.remove(name)
    if remaining:
        raise ValueError(f"Missing paired receipts: {sorted(remaining)}")


def pictures_to_keep(work, games):
    rows = [rows_by_frame(work / game) for game in games]
    shared = sorted(rows[0].keys() & rows[1].keys())
    first = next((f for f in shared if move(rows[0][f]) != move(rows[1][f])), None)
    needed = {}
    for game, turns in zip(games, rows, strict=True):
        last = max(turns)
        selected = {f for f, turn in turns.items() if turn["seconds"] <= 12}
        selected.update({first, last, last - turns[last]["grid_frames"]} & turns.keys())
        keys = {turns[f]["image_sha256"] for f in selected}
        keys.update(key for _, key in read(work / game / "last-pair.json"))
        needed[game] = keys
    return needed


def read_pictures(archive, work, needed, *, members=zstd_members):
    shared = {}
    per_game = {game: {} for game in needed}
    seen_paths = {}
    sources = {}
    keep_keys = set.union(*needed.values())
    sizes = {}
    photos = work / "selected"
    photos.mkdir()
    with members(archive) as stream:
        for item in stream:
            path = PurePosixPath(item.name)
            if len(path.parts) != 3 or path.parts[0] not in needed or path.parts[1] != "decision-pictures":
                continue
            game, key = path.parts[0], path.stem
            if path.suffix != ".jpg" or path in seen_paths:
                raise ValueError(f"Unexpected archived picture: {path}")
            if item.islnk():
                if seen_paths.get(PurePosixPath(item.linkname)) != key:
                    raise ValueError(f"Invalid shared camera link at {path}")
            elif item.isfile():
                jpeg = stream.extractfile(item).read()
                if sha256(jpeg).hexdigest() != key:
                    raise ValueError(f"Damaged game picture: {path}")
                if key not in shared:
                    shared[key] = read_panel(score_panel(jpeg))
                    sizes[key] = len(jpeg)
                    if key in keep_keys:
                        saved = photos / (key + ".jpg")
                        saved.write_bytes(jpeg)
                        sources[key] = saved
            else:
                raise ValueError(f"Expected an original picture at {path}")
            seen_paths[path] = key
            per_game[game][key] = shared[key]
    copied_bytes = 0
    for game, keys in needed.items():
        for key in keys:
            if key not in per_game[game]:
                raise ValueError(f"Missing pictured evidence in {game} for {key}")
            destination = work / game / "decision-pictures" / (key + ".jpg")
            try:
                destination.hardlink_to(sources[key])
            except OSError:
                shutil.copyfile(sources[key], destination)
                copied_bytes += sizes[key]
    return per_game, {
        "camera_paths": len(seen_paths), "distinct_original_pictures": len(shared),
        "original_picture_bytes": sum(sizes.values()), "retained_full_pictures": len(sources),
        "retained_picture_bytes": sum(sizes[key] for key in sources) + copied_bytes,
    }


def audit_archive(stages, archive, expected_sha, board, builds, schedule):
    if digest(archive) != expected_sha:
        raise ValueError("Compressed recording differs from its receipt")
    return audit_members(stages, archive, board, builds, schedule)


def audit_members(stages, archive, board, builds, schedule, *, members=zstd_members, work_dir=None):
    if board not in read(schedule)["boards"] or Path(board).name != board:
        raise ValueError("Unknown registered board")
    sys.path[:0] = [str(stages / "released/source"), str(stages / "released/kit")]
    games = [board + "-" + name for name in ("released", "trial")]
    with (TemporaryDirectory() if work_dir is None else nullcontext(work_dir)) as scratch:
        work = Path(scratch)
        copy_receipts(archive, work, games, members=members)
        per_game, storage = read_pictures(archive, work, pictures_to_keep(work, games), members=members)
        pictures = {"release": per_game[games[0]], "trial": per_game[games[1]]}
        result = audit(stages, work, board, builds=builds, schedule_file=schedule, picture_scores=pictures)
    return result, storage


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("stages", type=Path)
    parser.add_argument("archive", type=Path)
    parser.add_argument("receipt", type=Path)
    parser.add_argument("board")
    parser.add_argument("--builds", type=Path, default=HERE / "builds.json")
    parser.add_argument("--schedule", type=Path, default=HERE / "schedule.json")
    parser.add_argument("--check", type=Path, required=True)
    parser.add_argument("--published-pair", help="Compare an earlier pair in a multi-board results file")
    args = parser.parse_args()
    entry = read(args.receipt)
    sha = entry.get(args.archive.name, entry)["sha256"]
    result, storage = audit_archive(args.stages.resolve(), args.archive, sha, args.board, args.builds, args.schedule)
    expected = read(args.check)
    compared = result
    if args.published_pair:
        expected = expected["pairs"][args.published_pair]
        compared = dict(result["comparison"])
        compared["valid_comparison"] = compared.pop("pre_move_opening_receipt_valid")
    if compared != expected:
        raise ValueError("Streamed scorecard differs from the original paired audit")
    print(json.dumps({"archive": args.archive.name, "sha256": sha, "scorecard_matches": True, **storage}, indent=2))
