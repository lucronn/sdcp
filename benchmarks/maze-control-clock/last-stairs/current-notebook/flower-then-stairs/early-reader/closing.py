"""Save the original last six seconds for a small, independently playable excerpt."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import tarfile
from tempfile import TemporaryDirectory


def capture(root, board, output):
    scores = json.loads((root / "evidence/scores.json").read_bytes())
    assert scores["board"] == board
    rows = {}
    seen = set()
    with TemporaryDirectory() as temp, tarfile.open(output, "w:gz") as arc:
        tmp = Path(temp)
        for disk_name, role in (("released", "release"), ("trial", "trial")):
            path = root / "games" / (board + "-" + disk_name)
            turns = [
                json.loads(line)
                for line in (path / "turns.jsonl").read_bytes().splitlines()
            ]
            end = scores["final_pictures"][role]["last_decision_frame"]
            rows[role] = []
            for turn in turns:
                frame, key = turn["frame"], turn["image_sha256"]
                if frame < end - 120:
                    continue
                rows[role].append(
                    dict(
                        frame=frame,
                        picture=key,
                        tool=turn["tool"],
                        params=turn["params"],
                    )
                )
                if key not in seen:
                    photo = path / "decision-pictures" / (key + ".jpg")
                    assert sha256(photo.read_bytes()).hexdigest() == key
                    arc.add(photo, arcname="pictures/" + photo.name)
                    seen.add(key)
            assert rows[role][-1]["frame"] == end
        journal = tmp / "turns.json"
        journal.write_text(json.dumps(rows, indent=2) + "\n")
        arc.add(journal, arcname=journal.name)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("board")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    capture(args.root, args.board, args.output)
