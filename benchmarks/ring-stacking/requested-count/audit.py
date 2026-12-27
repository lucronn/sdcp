"""Check every original organizer request, then score the stack seen in the camera."""
from argparse import ArgumentParser
from functools import partial
from hashlib import sha256
import json
from pathlib import Path
import sys
import tarfile
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from zlib import crc32

from record import BENCH, BOOKS, CASES, HERE, SDK, digest, read
from score import score
from stage import GOAL, CONTROLS

sys.path.insert(0, str(BENCH / "unfamiliar-paddle"))
from camera_replay import camera_turns


def serializer(kit):
    for name, expected in read(SDK)["files"].items():
        if name.startswith(("gga/", "kaggle_evaluation/")) and digest(kit / name) != expected:
            raise ValueError(f"Organizer source mismatch at {name}")
    sys.path.insert(0, str(kit))
    from kaggle_evaluation.core.relay import Client
    return partial(Client.serialize_request, None)


def inspect_archive(archive, case, role, serialize):
    return inspect_recording(archive, case, CASES[case], BOOKS[role], serialize)


def inspect_recording(archive, case, spec, book, serialize):
    settings = spec["seconds"], spec["count"], spec["day"], spec["salt"]
    with TemporaryDirectory() as temp, tarfile.open(archive) as bundle:
        bundle.extractall(temp, filter="data")
        folder = Path(temp) / "game"
        run = read(folder / "practice.json")
        assert run["game"] == "board" and run["source_sha256"] == book["agent"]
        assert run["seed"] == crc32((spec["salt"] + ":board").encode())
        assert run["practice_date"] == spec["day"] and run["practice_seed_salt"] == spec["salt"]
        requests = sha256()
        for turn, context, observation, _, _ in camera_turns(folder, run["steps"], serialize):
            info = observation["info"]
            assert [info["width"], info["height"]] == spec["viewport"]
            assert info["description"] == spec["setup"] + " " + GOAL and info["controls"] == CONTROLS
            assert info["fps"] == 20 and info["grid_frames"] == 4
            assert not {"title", "genre", "game_id"}.intersection(info)
            assert turn["frame"] == context["frame"]
            requests.update(bytes.fromhex(context["wire_sha256"]))
        card = score(folder, case, book["notebook"], settings)
        card.update(request_digest=requests.hexdigest(), archive_sha256=digest(archive))
        return card


def host_scores(archive, host, serialize):
    pins = read(HERE / "archives.json")["games"][host]
    assert digest(archive) == pins["sha256"] and archive.stat().st_size == pins["bytes"]
    cards = {}
    with TemporaryDirectory() as temp, ZipFile(archive) as files:
        for case, spec in CASES.items():
            manifest = json.loads(files.read(case + "-game.json"))
            assert manifest["default_viewport"] == spec["viewport"]
            assert manifest["default_minutes"] == spec["seconds"] / 60
            assert manifest["games"]["board"]["description"] == spec["setup"] + " " + GOAL
            for role in spec["order"]:
                name = role + "-" + case
                path = Path(files.extract(name + ".tar.gz", temp))
                cards[name] = inspect_archive(path, case, role, serialize)
                path.unlink()
    return cards


def interrupted(archive, repeat, pin):
    """Retain the partial baseline and compare its overlapping prefix with the full run."""
    assert digest(archive) == pin["sha256"] and archive.stat().st_size == pin["bytes"]
    with ZipFile(archive) as files:
        first, = json.loads(files.read("gga_run_details.json"))["per_game_results"]
        assert first["crashed_twice"] and first["first_attempt"]["status"] == first["status"] == pin["error"]
        turns = list(map(json.loads, files.read("turns.jsonl").splitlines()))
        assert len(turns) == pin["turns"] and turns[-1]["frame"] == pin["last_frame"]
        assert turns[-1]["seconds"] == pin["last_seconds"]
        for turn in turns:
            key = turn["image_sha256"]
            assert sha256(files.read("pictures/" + key + ".jpg")).hexdigest() == key
    with ZipFile(repeat) as files, files.open("selected-five.tar.gz") as compressed:
        with tarfile.open(fileobj=compressed) as game:
            complete = {row["frame"]: row for row in map(json.loads, game.extractfile("game/turns.jsonl"))}
            assert first["seed"] == json.load(game.extractfile("game/practice.json"))["seed"]
    shared = [(row, complete[row["frame"]]) for row in turns if row["frame"] in complete]
    return dict(
        error=first["status"], retained=len(turns), last_seconds=turns[-1]["seconds"], common=len(shared),
        same_picture=sum(a["image_sha256"] == b["image_sha256"] for a, b in shared),
        same_move=sum((a["tool"], a["params"]) == (b["tool"], b["params"]) for a, b in shared),
    )


def decision(cards, checks, pins):
    pairs = {}
    for host in ("mac", "ubuntu"):
        for case in CASES:
            old = cards[host]["selected-" + case]
            new = cards[host]["trial-" + case]
            assert (old["notebook"], new["notebook"]) == (BOOKS["selected"]["notebook"], BOOKS["trial"]["notebook"])
            pairs[host + "-" + case] = dict(
                common_opening=old["seed"] == new["seed"] and old["first_photo"] == new["first_photo"],
                baseline_complete=old["complete_schedule"],
                trial_complete=new["complete_schedule"] and new["sdk_clean"],
                trial_minimum=new["minimum_met"],
                improved=new["completed"] and not old["completed"],
            )
    assert checks["selected"] == BOOKS["selected"]["notebook"]
    assert checks["candidate"] == BOOKS["trial"]["notebook"]
    controls = checks["ring_controls"] == 896 and checks["starter_controls"] == 596
    assert len(checks["games"]) == 8
    controls = controls and all(
        row["verified_requests"] == row["matching_controls"] == row["matching_archived_controls"]
        for row in checks["games"].values()
    )
    suites = [pins["mac_build"], *(pins["ubuntu"]["artifacts"][case] for case in CASES)]
    tested = all(s["installed_tests"] == BOOKS["trial"]["installed_tests"]
                 and s["notebook"] == BOOKS["trial"]["notebook"] for s in suites)
    passed = all(all(pair.values()) for pair in pairs.values())
    return dict(
        selected=BOOKS["selected"]["notebook"], trial=BOOKS["trial"]["notebook"],
        installed_suites=tested, historical_controls=controls, pairs=pairs,
        development_eligible=tested and controls and passed,
    )


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    cli.add_argument("kit", type=Path)
    args = cli.parse_args()
    if not __debug__:
        cli.error("Run with assertions enabled")
    serialize = serializer(args.kit.resolve())
    pins = read(HERE / "archives.json")
    results = {}
    for host, pin in pins["games"].items():
        results[host] = host_scores(args.directory / pin["name"], host, serialize)
    results["interrupted"] = interrupted(
        args.directory / pins["interrupted"]["name"], args.directory / pins["games"]["mac"]["name"],
        pins["interrupted"],
    )
    results["decision"] = decision(results, read(HERE / "controls.json"), pins)
    print(json.dumps(results, indent=2, allow_nan=False))
