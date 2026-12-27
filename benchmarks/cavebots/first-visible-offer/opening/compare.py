"""Compare two new organizer games with the two published Mac controls on the April map."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from score import score, turn


def compare(mac_archive, games, source):
    sys.path.insert(0, str(source))
    pin = json.loads((HERE.parent / "archives.json").read_bytes())["files"][mac_archive.name]
    if sha256(mac_archive.read_bytes()).hexdigest() != pin["sha256"]:
        raise ValueError("Unexpected original Mac archive")
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        with subprocess.Popen(["zstd", "-dc", mac_archive], stdout=subprocess.PIPE) as proc:
            with tarfile.open(mode="r|", fileobj=proc.stdout) as archive:
                for item in archive:
                    # Only the ordinary scoring ledgers and small witness images are required.
                    if item.isfile() and len(Path(item.name).parts) == 2:
                        archive.extract(item, root, filter="data")
            if proc.wait():
                raise ValueError("Could not restore the Mac receipts")
        expected = json.loads((HERE / "notebooks.json").read_bytes())
        scores, ledgers = {}, {}
        controls = {"selected": root/"selected", "trial": root/"trial"}
        original = json.loads((HERE.parent / "mac-results.json").read_bytes())["april"]
        for name, folder in {**controls, "opening":games/"opening", "later":games/"later"}.items():
            pin = original[name]["notebook"] if name in controls else expected[name]
            rows, result = score(folder, pin, "april")
            if name in controls:
                assert result == original[name]
            scores[name] = result
            ledgers[name] = rows
        assert len({r["seed"] for r in scores.values()}) == 1
        comparisons = {}
        for a in ("opening", "later"):
            comparisons[a] = {}
            for b in ("selected", "trial"):
                different_moves, different_photos = [], []
                for x,y in zip(ledgers[a], ledgers[b], strict=True):
                    assert x["frame"] == y["frame"]
                    if turn(x) != turn(y):
                        different_moves.append(dict(frame=x["frame"], new_move=turn(x), original_move=turn(y),
                                                    common_picture=x["image_sha256"]==y["image_sha256"]))
                    if x["image_sha256"] != y["image_sha256"]:
                        different_photos.append(x["frame"])
                comparisons[a][b] = dict(decisions=len(ledgers[a]), different_controls=len(different_moves),
                    different_decision_pictures=len(different_photos), first_different_move=next(iter(different_moves),None),
                    first_different_picture=next(iter(different_photos),None))
        return dict(map="april", games=scores, comparisons=comparisons)


if __name__ == "__main__":
    print(json.dumps(compare(*map(Path, sys.argv[1:])), indent=2))
