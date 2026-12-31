"""Pack replay ledgers and measured camera frames, or independently check the public bundle."""

import argparse
from pathlib import Path
from runpy import run_path
import shutil
import tarfile
from tempfile import TemporaryDirectory

from judge_schedule import digest, read, save
from replay_gpu import compare, pictures, turns
from score import benchmarks_dir


def pack(run, original, font_source, output):
    report = read(run / "replay-agreement.json")
    if digest(original) != report["archive_sha256"]:
        raise ValueError("The GPU archive differs from the replay registration")
    with TemporaryDirectory(prefix="gga-replay-evidence-") as tmp:
        work = Path(tmp)
        with tarfile.open(original) as incoming:
            incoming.extractall(work / "gpu", filter="data")
        bundle = work / "evidence"
        bundle.mkdir()
        for name in ("bundle.js", "runtime-LICENSE.txt", "LICENSE.txt"):
            shutil.copyfile(font_source / name, bundle / name)
        shutil.copyfile(run / "replay-agreement.json", bundle / "replay-agreement.json")
        for game in report["games"]:
            name = game["game"]
            src = (work / "gpu" / name, run / "episodes" / name)
            a, b = (pictures(turns(folder)) for folder in src)
            shared = sorted(a.keys() & b.keys())
            sampled = [f for f in shared if (f - shared[0]) % 20 == 0]
            for side, folder, images in zip(("gpu", "local"), src, (a, b), strict=True):
                dest = bundle / side / name
                (dest / "pictures").mkdir(parents=True)
                for file in ("turns.jsonl", "gateway.json", "measurement.json"):
                    shutil.copyfile(folder / file, dest / file)
                keys = {images[f] for f in sampled}
                keys.update(read(folder / "measurement.json")["confirmed_jpegs"])
                for key in keys:
                    photo = folder / "pictures" / (key + ".jpg")
                    if digest(photo) != key:
                        raise ValueError(f"{name}: original camera bytes differ from the ledger")
                    shutil.copyfile(photo, dest / "pictures" / photo.name)
        with tarfile.open(output, mode="x:gz") as archive:
            archive.add(bundle, arcname="evidence")


def verify(archive, benchmarks):
    pixel_reader = run_path(str(benchmarks / "round-entry/one-key/counter.py"))["reader"]
    lamps = run_path(str(benchmarks / "independent-circuit/grade.py"))["lamps"]
    with TemporaryDirectory(prefix="gga-replay-check-") as tmp, tarfile.open(archive) as packed:
        root = Path(tmp) / "evidence"
        packed.extractall(tmp, filter="data")
        read_points = pixel_reader(root / "bundle.js")
        receipt = read(root / "replay-agreement.json")
        if [g["game"] for g in receipt["games"]] != receipt["registered_games"]:
            raise ValueError("The published games differ from the registration")
        for game in receipt["games"]:
            name = game["game"]
            a, b = (root / side / name for side in ("gpu", "local"))
            measurements = []
            for folder in (a, b):
                observed = read(folder / "measurement.json")
                measurements.append(observed)
                index = pictures(turns(folder))
                photos = folder / "pictures"
                for photo in photos.iterdir():
                    if digest(photo) != photo.stem:
                        raise ValueError(f"{name}: corrupted score or sampled camera photo")
                frames = observed["confirmed_frames"]
                if (frames[1] != frames[0] + 1 or [index[f] for f in frames] != observed["confirmed_jpegs"]
                        or observed["game_s"] != receipt["duration_per_game_s"]):
                    raise ValueError(f"{name}: invalid score witness or duration")
                for key in observed["confirmed_jpegs"]:
                    image = (photos / (key + ".jpg")).read_bytes()
                    if name in ("divarr", "parking"):
                        points = read_points(image)[("score", "high").index(observed["counter"])]
                    else:
                        points = lamps(image)
                    if points != observed["points"]:
                        raise ValueError(f"{name}: pictured value differs from the credited points")
            recomputed = compare(a, b, *measurements)
            # The first eight-game run predates the three optional host timing fields.
            timing = {"median_reply_ms", "p95_reply_ms", "picture_stats"}
            for side in ("gpu", "local"):
                if timing.isdisjoint(game["hosts"][side]):
                    for key in timing:
                        del recomputed["hosts"][side][key]
            if recomputed != game:
                raise ValueError(f"{name}: the independent replay comparison differs")
        games = receipt["games"]
        return dict(rehearsal=receipt["rehearsal"], ranked_sha256=receipt["ranked_sha256"],
                    seed_salt=receipt["seed_salt"], evidence_sha256=digest(archive), games=len(games),
                    score_matches=sum(g["points_delta"] == 0 for g in games),
                    acknowledged=sum(g["acknowledged_programs"] for g in games),
                    matched=sum(g["matched_programs"] for g in games),
                    extra_non_skip=sum(len(g["extra_non_skip_frames"]) for g in games),
                    common_frames=sum(g["camera"]["common_frames"] for g in games),
                    exact_jpegs=sum(g["camera"]["exact_jpeg"] for g in games),
                    sampled_frames=sum(g["camera"]["sampled_frames"] for g in games),
                    gpu_only_frames=sum(g["camera"]["gpu_only_frames"] for g in games),
                    local_only_frames=sum(g["camera"]["local_only_frames"] for g in games))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    create = commands.add_parser("pack")
    for arg in ("run", "original", "font_source", "output"):
        create.add_argument(arg, type=Path)
    check = commands.add_parser("verify")
    check.add_argument("archive", type=Path)
    check.add_argument("--benchmarks", type=Path, default=benchmarks_dir())
    check.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.command == "pack":
        pack(args.run, args.original, args.font_source, args.output)
    else:
        checked = verify(args.archive, args.benchmarks)
        if args.output:
            save(args.output, checked)
        print(checked)
