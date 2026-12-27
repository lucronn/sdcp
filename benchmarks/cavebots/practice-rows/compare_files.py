"""Compare all files the practice recorder writes for a recorded game."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from measure import replay


def record(installation, folder, digs):
    sys.path.insert(0, str(installation.resolve()))
    from practice_notebook import Observations

    with TemporaryDirectory() as scratch:
        destination = Path(scratch)
        (destination / "opening").mkdir()
        observer = Observations("cavebots", destination, cave_digs=digs, hash_frames=True)
        try:
            for packet, reply in replay(folder):
                # Supply packets at the consumer's pace, independent of the game clock.
                observer.queue.put((packet, reply, 0), timeout=5)
        finally:
            observer.finish()
        hashes = {str(p.relative_to(destination)): sha256(p.read_bytes()).hexdigest()
                  for p in sorted(destination.rglob("*")) if p.is_file()}
        events = [json.loads(line) for line in (destination / "turns.jsonl").read_text().splitlines()]
        original = (folder / "turns.jsonl").read_text().splitlines()
        for event, line in zip(events, original, strict=True):
            logged = json.loads(line)
            for key in ("cave_scene", "cave_build_offer", "cave_build_spend", "dig_click", "dig_outcome"):
                expected = None if not digs and key.startswith("dig_") else logged.get(key)
                if event.get(key) != expected:
                    raise ValueError(f"{key} mismatch at frame {logged['frame']}")
        return dict(turns=observer.count, files=len(hashes),
                    pictures=sum(k.endswith((".jpg", ".png")) for k in hashes),
                    dig_sheets=sum(k.startswith("cave-dig-") for k in hashes),
                    manifest_sha256=sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest())


def compare(original, trial, folders):
    results = []
    for folder in folders:
        for option in ("enabled", "disabled"):
            def run(install):
                command = [sys.executable, "-B", __file__, "--record", install, folder, option]
                return json.loads(subprocess.check_output(command))

            first, second = run(original), run(trial)
            if first != second:
                raise ValueError(f"Recorded files differ in {folder} with dig verification {option}")
            results.append(dict(recording=folder.name, dig_verification=option, **first))
    return results


if __name__ == "__main__":
    if sys.argv[1] == "--record":
        report = record(Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4] == "enabled")
    else:
        before, after, *games = map(Path, sys.argv[1:])
        if not games:
            raise SystemExit("Supply two installations and one or more game folders")
        report = compare(before, after, games)
    print(json.dumps(report, indent=2))
