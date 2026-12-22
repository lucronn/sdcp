"""Run the registered four flight clocks on the six-core guest after the full roster."""
import argparse
from hashlib import file_digest
import json
from pathlib import Path
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
PLAYER = HERE.parents[2] / "maze-control-clock/play.py"
ORDER = ("A-live", "A-playback", "B-playback", "B-live")
RECORDS = ("turns.json", "callback.jsonl", "participant.log", "gga_run_details.json",
           "submission.parquet", "run.json")


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def capture(guest):
    selection = read(HERE.parent / "selection.json")
    stage = read(guest / "stage.json")
    receipt = read(guest / "finished.json")
    assert receipt["archive"] == digest(guest / "linux-originals.tar.gz")
    book = guest / "current.ipynb"
    package = guest / "practice-source.tar.gz"
    assert stage["inputs"]["current.ipynb"] == digest(book) == selection["selected"]
    assert digest(package) == selection["practice_source"]
    root = guest / "flight-clock"
    root.mkdir()
    source = root / "source"
    with tarfile.open(package) as tar:
        tar.extractall(source, filter="data")
    rebuilt = root / "rebuilt.ipynb"
    subprocess.run([sys.executable, source / "build_submission.py", rebuilt], cwd=source, check=True)
    assert rebuilt.read_bytes() == book.read_bytes()
    kit = guest / "official"
    first = root / "A-live/turns.json"
    metadata = {"order": list(ORDER), "stage": stage, "stock_archive": receipt["archive"],
                "source": digest(package), "play": digest(PLAYER),
                "diagnostic_agent": digest(PLAYER.with_name("participant.py"))}
    (root / "machine.json").write_text(json.dumps(metadata, indent=2) + "\n")
    for name in ORDER:
        command = [sys.executable, PLAYER, source, kit, book, root / name, root / "pictures",
                   "--game", "asteroid_capitalist", "--organizer-date"]
        if name.endswith("playback"):
            command.extend(("--tape", first))
        with (root / (name + ".log")).open("x") as log:
            subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=True)
        game, = read(root / name / "gga_run_details.json")["per_game_results"]
        print(name, game["seed"], game["render_stats"]["episode_wall_s"], flush=True)


def pack(guest):
    root = guest / "flight-clock"
    if not root.is_dir():
        raise FileNotFoundError(root)
    # Retain partial originals on a failed launch, too. Do not archive the participant worktree.
    archive = guest / "flight-clock.tar.gz"
    temporary = guest / "flight-clock.tar.gz.part"
    with tarfile.open(temporary, "w:gz", compresslevel=1) as bundle:
        for relative in ["machine.json", "pictures", *(name + ".log" for name in ORDER),
                         *(f"{name}/{record}" for name in ORDER for record in RECORDS)]:
            path = root / relative
            if path.exists():
                bundle.add(path, arcname=relative)
    temporary.replace(archive)
    print("Originals", archive.stat().st_size, digest(archive), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("guest", type=lambda value: Path(value).resolve())
    parser.add_argument("--pack", action="store_true")
    args = parser.parse_args()
    if args.pack:
        pack(args.guest)
    else:
        capture(args.guest)
