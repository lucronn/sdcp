"""Compare two frozen notebooks on four solved ring cameras and four public starters."""
from argparse import ArgumentParser
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
sys.path.insert(0, str(BENCH / "submission-output/episode-boundaries"))
from rehearse import digest, episodes, play, read, server

RINGS = (
    (HERE.parent, "mac-ring-games.tar.gz", ("trial-wide", "trial-narrow"), 149),
    (HERE.parent / "confirmed-moves", "mac-confirmed-games.tar.gz", ("revised-four", "revised-square"), 299),
)
STARTERS = ("off_line", "blarglike", "cavebots", "asteroid_capitalist")


def recordings(archives, mixed, scratch):
    cameras = {}
    for study, filename, names, steps in RINGS:
        archive = archives / filename
        expected = read(study / "archives.json")["assets"][filename]
        if digest(archive) != expected["sha256"]:
            raise ValueError(f"Different archive for {filename}")
        with tarfile.open(archive) as bundle:
            bundle.extractall(scratch, filter="data")
        scores = read(study / "mac-results.json")
        for name in names:
            card = scores[name]
            (game, folder, recorded), = episodes(scratch / name)
            if not (game == "board" and card["completed"] and card["minimum_met"]
                    and recorded == card["decisions"] == steps
                    and read(folder / "practice.json")["notebook_sha256"] == card["notebook"]):
                raise ValueError(f"Expected the solved recording for {name}")
            cameras[name] = folder, steps

    public = {name: (folder, steps) for name, folder, steps in episodes(mixed)}
    for name in STARTERS:
        if public[name][1] != 149:
            raise ValueError(f"Incomplete starter recording for {name}")
        cameras[name] = public[name]
    return cameras


def verify_starter_requests(reference):
    study = BENCH / "odd-color-tiles/faint-colors"
    ledger = study / "public-controls.jsonl"
    if digest(ledger) != read(study / "public-starters.json")["controls_sha256"]:
        raise ValueError("Different public starter ledger")
    published = [(row["game"], row["request"]) for row in map(json.loads, ledger.read_bytes().splitlines())]
    replayed = [(name, packet) for name in STARTERS for packet, _ in reference[name]]
    if replayed != published:
        raise ValueError("The starter requests differ from the published circuit")


def compare(archives, mixed, selected, candidate, reader, kit):
    sys.path[:0] = [str(kit), str(reader)]
    base = read(BENCH / "racing-health/visible-bottom/package.json")
    trial = read(HERE / "package.json")
    if (trial["parent"] != base["source"] or digest(selected) != base["notebook"]
            or digest(candidate) != trial["notebook"]):
        raise ValueError("The notebooks differ from the registered comparison")
    report = dict(selected=base["notebook"], candidate=trial["notebook"],
                  reader=digest(reader / "practice_notebook.py"), games={})
    reference = {}
    with TemporaryDirectory() as directory:
        cameras = recordings(archives, mixed, Path(directory))
        for role, book in (("selected", selected), ("candidate", candidate)):
            with TemporaryDirectory() as temp, server(reader, kit, book, Path(temp) / "server") as (client, _):
                for name, camera in cameras.items():
                    actions, score = play(client, camera, StringIO(), expected=reference.get(name))
                    count = score["turns"]
                    if role == "selected":
                        reference[name] = actions
                    if score["first_difference"]:
                        raise ValueError(f"Different command on {name}: {score['first_difference']}")
                    if score["matches_live"] != count:
                        raise ValueError(f"{role} differed from the archived commands on {name}")
                    if role == "candidate":
                        trace = json.dumps(reference[name], sort_keys=True, separators=(",", ":"))
                        report["games"][name] = dict(
                            verified_requests=count, matching_controls=score["matches_fresh"],
                            matching_archived_controls=score["matches_live"],
                            request_and_action_sha256=sha256(trace.encode()).hexdigest(),
                        )
                    print(role, name, count, file=sys.stderr, flush=True)
            if role == "selected":
                verify_starter_requests(reference)
    games = report["games"]
    report["ring_controls"] = sum(row["matching_controls"] for name, row in games.items() if name not in STARTERS)
    report["starter_controls"] = sum(games[name]["matching_controls"] for name in STARTERS)
    return report


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for arg in ("archives", "mixed", "selected", "candidate", "reader", "kit"):
        cli.add_argument(arg, type=lambda value: Path(value).resolve())
    print(json.dumps(compare(**vars(cli.parse_args())), indent=2))
