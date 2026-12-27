"""Find the first different command on the same physical course, retaining both pictures."""
import json
from pathlib import Path
import sys
from hashlib import sha256
from evidence import SQUARE
from verify import CASES, verify

HERE = Path(__file__).resolve().parent


def paired(original, revised, case):
    settings = CASES["four"] if case == "four" else SQUARE
    sides = []
    for folder, package in ((original, HERE.parent), (revised, HERE)):
        identity = json.loads((package / "package.json").read_bytes())["notebook"]
        card = verify(folder, case, identity, settings=settings)
        rows = [json.loads(row) for row in (folder / "turns.jsonl").read_bytes().splitlines()]
        sides.append((card, rows))
    (a, old), (b, new) = sides
    if a["seed"] != b["seed"] or [r["frame"] for r in old] != [r["frame"] for r in new]:
        raise ValueError("The two games have different seeds or decision schedules")
    gap = None
    same = []
    for idx, (left, right) in enumerate(zip(old, new, strict=True)):
        if left["image_sha256"] == right["image_sha256"]:
            same.append(left["frame"])
        if (left["tool"], left["params"]) != (right["tool"], right["params"]):
            def witness(folder, row):
                photo = row["image_sha256"]
                if sha256((folder / "pictures" / (photo + ".jpg")).read_bytes()).hexdigest() != photo:
                    raise ValueError("First different command has no authenticated photograph")
                return {"tool":row["tool"], "params":row["params"], "previous_receipt":row["previous"], "photo":photo}
            gap = {"frame":left["frame"],"decision":idx + 1,"same_picture":same[-1:] == [left["frame"]],
                   "before":witness(original,left),"after":witness(revised,right)}
            break
    keys = ("notebook","complete_schedule","decisions","receipts","completed","first_final_s","game_drops",
            "minimum_met","same_peg_returns","space_presses","credited_lifts_and_drops","final_photo")
    return {"case":case,"seed":a["seed"],"first_difference":gap,"identical_decision_pictures_through_difference":same,
            "original":{k:a[k] for k in keys},"revised":{k:b[k] for k in keys}}


if __name__ == "__main__":
    old, new, case = sys.argv[1:]
    print(json.dumps(paired(Path(old), Path(new), case), indent=2))
