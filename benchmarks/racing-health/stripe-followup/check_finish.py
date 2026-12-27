"""Rebuild practice receipts from original SDK requests and check every supplied picture."""
from argparse import ArgumentParser
from functools import partial
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import sys
import tarfile
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from zipfile import Path as CameraPath, ZipFile

HERE = Path(__file__).resolve().parent
ORIGINAL = HERE.parent / "one-step-in-reserve" / "results"
camera_turns = run_path(str(HERE.parents[1] / "unfamiliar-paddle/camera_replay.py"))["camera_turns"]


def read(path):
    return json.loads(path.read_bytes())


def paired_cameras(metadata):
    """Resolve the archive's shared JPEGs without writing the game to disk."""
    with urlopen(metadata["url"], timeout=120) as response:
        blob = response.read()
    assert len(blob) == metadata["bytes"] and sha256(blob).hexdigest() == metadata["sha256"]
    data = BytesIO()
    with tarfile.open(fileobj=BytesIO(blob), mode="r:gz") as tar, ZipFile(data, "w") as files:
        for member in tar:
            if member.islnk():
                content = files.read(member.linkname)
            else:
                content = tar.extractfile(member).read()
            files.writestr(member.name, content)
        assert len(files.namelist()) == metadata["files"]
    return ZipFile(data)


def check_camera(folder, output, record, audit):
    from agent import track_image
    from kaggle_evaluation.core.relay import Client
    from practice_notebook import Observations, game_receipt
    from race_score import RaceScores, read_race_score

    old = read(folder / "practice.json")
    run, = read(folder / "gga_run_details.json")["per_game_results"]
    assert old["notebook_sha256"] == record["notebook"] == audit["notebook"]
    assert old["practice_score"] == record["peak"]
    output.joinpath("opening").mkdir()
    observer = Observations("off_line", output, hash_frames=True)
    expected = RaceScores()
    supplied = {}
    actions = []
    serialize = partial(Client.serialize_request, None)
    try:
        for turn, _, obs, _, _ in camera_turns(folder, 2999, serialize):
            fps, cadence = obs["info"]["fps"], obs["info"]["grid_frames"]
            assert (fps, cadence) == (20, 4)
            assert obs["frames"][-1][1] == obs["image"]
            for seconds, jpeg in obs["frames"]:
                tick = round(seconds * fps)
                assert tick == len(supplied) + 1 and abs(tick / fps - seconds) < 1e-6
                screen, value = read_race_score(track_image(jpeg))
                supplied[tick] = (screen, value, sha256(jpeg).hexdigest())
                expected.observe(tick, screen, value)
            assert tick == turn["frame"] == obs["frame"]
            assert supplied[tick] == (turn["race_screen"], turn["race_score"], turn["image_sha256"])
            args = dict(frame=obs["frame"], elapsed_s=obs["elapsed_s"], image=obs["image"],
                        frames=obs["frames"], last_action=obs["last_action"], fps=fps, grid_frames=cadence)
            reply = dict(tool=turn["tool"], params=turn["params"])
            actions.append([tick, turn["tool"], turn["params"]])
            # The offline replay can run faster than the live worker consumes pictures.
            observer.queue.put((args, reply, turn["relay_ms"]), timeout=10)
    finally:
        observer.finish()
    assert len(supplied) == audit["pictures_verified"] == 11996
    assert expected.peak == audit["race"]["peak"]
    rebuilt = game_receipt("off_line", 10, run, old["gateway_row"], observer,
                           old["notebook_sha256"], old["source_sha256"])
    rows = [json.loads(line) for line in (output / "turns.jsonl").read_text().splitlines()]
    assert len(rows) == rebuilt["steps"] == 2999
    assert [[t["frame"], t["tool"], t["params"]] for t in rows] == actions
    for key in ("racing_line", "decision_grid", "racing_opening", "raw_score", "gateway_row"):
        assert rebuilt[key] == old[key], key
    extra = []
    for row in rows:
        for item in row.get("race_finish", []):
            assert supplied[item["frame"]] == (item["screen"], item["score"], item["image_sha256"])
            extra.append(item)
    photo = rebuilt["practice_score"]["picture"]
    assert supplied[photo["frame"]] == (photo["screen"], photo["score"], photo["sha256"])
    assert sha256((output / photo["image"]).read_bytes()).hexdigest() == photo["sha256"]
    full = expected.summary()
    agrees = all(rebuilt["racing"][k] == full[k]
                 for k in ("best_visible", "completed_hud_peaks", "completed_scores"))
    return dict(requests=len(rows), pictures=len(supplied), notebook=old["notebook_sha256"],
                original=old["practice_score"]["picture"], recovered=photo, extra=extra,
                completed_scores=rebuilt["racing"]["completed_scores"],
                completed_hud_peaks=rebuilt["racing"]["completed_hud_peaks"],
                full_camera=expected.peak, agrees=agrees)


def check_pair(root):
    metadata = read(root / "off_line-archive.json")
    result = {}
    with paired_cameras(metadata) as archive:
        for role in ("selected", "trial"):
            with TemporaryDirectory() as directory:
                record = read(root / f"{role}-off_line.json")
                audit = read(root / f"{role}-off_line.audit.json")
                result[role] = check_camera(CameraPath(archive, at=role + "/off_line/"),
                                            Path(directory), record, audit)
    return dict(archive=metadata["sha256"], games=result)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("kit", type=Path)
    parser.add_argument("target", type=Path)
    parser.add_argument("courses", nargs="+")
    parser.add_argument("--results", type=Path, default=ORIGINAL)
    args = parser.parse_args()
    sys.path[:0] = [str(args.source.resolve()), str(args.kit.resolve())]
    args.target.mkdir(exist_ok=True)
    for course in args.courses:
        report = check_pair(args.results / course)
        (args.target / (course + ".json")).write_text(json.dumps(report, indent=2) + "\n")
        for role, entry in report["games"].items():
            print(course, role, entry["original"]["score"], entry["recovered"]["score"],
                  entry["full_camera"]["score"], len(entry["extra"]), entry["agrees"], flush=True)
