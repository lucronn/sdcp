"""Read the original October scoreboard pictures and the organizer's saved results."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from measure import camera_file, compare, read, rows_by_frame


def first_settled_walls(folder, rows):
    from agent import dungeon_scene
    from practice_notebook import pictured_daily_date
    previous = None
    for frame,row in rows.items():
        if row["seconds"] > 12:
            break
        jpeg = camera_file(folder,row["image_sha256"]).read_bytes()
        date = pictured_daily_date(jpeg)
        cells,hud = dungeon_scene(jpeg)
        if date is None or hud.get("floor") != 1 or cells.count("@") != 1 or cells.count(">") != 1:
            previous = None
            continue
        walls = sha256(bytes(c == "#" for c in cells)).hexdigest()
        if previous and (date,walls,frame-row["grid_frames"]) == previous[:3]:
            return {"date":date,"walls_sha256":walls,"frames":[previous[2],frame],
                    "pictures":[previous[3],row["image_sha256"]]}
        previous = (date,walls,frame,row["image_sha256"])
    return None


def shared_score(folder, rows, frame):
    from camera import score_panel, read_panel
    samples = []
    for endpoint in (frame-rows[frame]["grid_frames"],frame):
        if endpoint not in rows:
            return None
        row = rows[endpoint]
        raw = camera_file(folder,row["image_sha256"]).read_bytes()
        if sha256(raw).hexdigest() != row["image_sha256"]:
            raise ValueError("Damaged shared-clock picture")
        samples.append(read_panel(score_panel(raw)))
    if any(not h for h in samples):
        return None
    counters = [(h["floor"],h["nutrients"],h["score"]) for h in samples]
    if counters[0] != counters[1]:
        return None
    return {"frame":frame,"seconds":rows[frame]["seconds"],"score":counters[0][2],
            "pictures":[rows[i]["image_sha256"] for i in (frame-rows[frame]["grid_frames"],frame)]}


def check(root):
    sys.path[:0] = [str(root/"released/source"), str(root/"released/kit")]
    identities = json.loads((HERE / "identity.json").read_bytes())
    result = compare(root / "released", root / "trial", root / "october-released",
                     root / "october-trial", 120, identities=identities)
    folders = {role:root/("october-"+role) for role in ("released","trial")}
    rows = {k:rows_by_frame(v) for k,v in folders.items()}
    witnesses = {}
    for role,folder in folders.items():
        if read(folder/"practice.json")["practice_date"] != "2027-10-19":
            raise ValueError("The organizer was asked to play a different date")
        witnesses[role] = first_settled_walls(folder,rows[role])
        if witnesses[role] and witnesses[role]["date"] != "2027-10-19":
            raise ValueError("The pictured date differs from the registered October board")
    if all(witnesses.values()) and witnesses["released"]["walls_sha256"] != witnesses["trial"]["walls_sha256"]:
        raise ValueError("Settled first-floor walls differ between players")
    result["settled_first_floor"] = witnesses
    shared = rows["released"].keys() & rows["trial"].keys()
    result["last_shared_camera"] = ({k:shared_score(v,rows[k],max(shared)) for k,v in folders.items()}
                                    if shared else None)
    return result


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    result = check(args.root.resolve())
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
