"""Recheck the four revised games and compare repeat openings to their first attempts."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from statistics import median
import sys
import tarfile

import numpy as np
from PIL import Image
from regression import revised

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from verify import board_state, check_case
CASES=(("known4",4,"repeat",0),("known5",5,"repeat",1),
       ("fresh4",4,"fresh",0),("fresh5",5,"fresh",1))


def opening(folder):
    with tarfile.open(folder/"take1.tar.gz") as tape:
        first=json.loads(tape.extractfile("take1/turns.jsonl").readline())
        raw=tape.extractfile("take1/pictures/"+first["image"]+".jpg").read()
        assert sha256(raw).hexdigest()==first["image"]
    return Image.open(BytesIO(raw)).convert("L")


def compare_printed_openings(a,b,n):
    old,new=opening(a),opening(b)
    assert board_state(old,n)==board_state(new,n)
    old,new=(np.asarray(im,dtype=np.int16) for im in (old,new))
    # Compare the little printed diagrams independently of each cell's fill.
    origin=(248-n*48)//2
    errors=[]
    for i in range(n*n):
        cx=origin+(i%n)*48+24
        cy=origin+(i//n)*48+24
        rows=slice(cy-9,cy+10)
        cols=slice(cx-9,cx+10)
        errors.append(float(np.abs(old[rows,cols]-new[rows,cols]).mean()))
    count=sum(err<=5 for err in errors)
    assert count>=n*n-2
    return {"equal_initial_tile_states":n*n,"matching_printed_centers":count}


def settled_state(picture, n):
    """Require nearly uniform fills around each icon before timing confirmation."""
    counts = np.asarray(picture.convert("L"))
    origin = (counts.shape[0] - n * 48) // 2
    mask = np.ones((40, 40), dtype=bool)
    mask[9:31, 9:31] = False
    result = 0
    for cell in range(n * n):
        row, col = divmod(cell, n)
        y, x = origin + row * 48 + 4, origin + col * 48 + 4
        fill = counts[y:y+40, x:x+40][mask]
        if np.mean(fill <= 125) >= .93:
            continue
        if np.mean(fill >= 211) < .93:
            return None
        result |= 1 << cell
    return result


def check_predictions(folder, n):
    with tarfile.open(folder/"take1.tar.gz") as tape:
        members=set(tape.getnames())
        def read(name):
            return tape.extractfile("take1/"+name).read()
        rows=[json.loads(line) for line in read("turns.jsonl").splitlines()]
        forecasts=[json.loads(line) for line in read("predictions.jsonl").splitlines()] if "take1/predictions.jsonl" in members else []
        images={}
        settled = {}
        def board(i):
            digest=rows[i]["image"]
            if digest not in images:
                picture = Image.open(BytesIO(read("pictures/"+digest+".jpg")))
                settled[digest] = settled_state(picture, n)
                try:
                    images[digest]=board_state(picture,n)
                except ValueError:
                    images[digest]=None
            return images[digest]
        end=board_state(Image.open(BytesIO(read("board-after.png"))),n)
        clicks=[i for i,row in enumerate(rows) if "input" in row]
        by_frame={r["frame"]:r for r in forecasts}
        assert len(by_frame)==len(forecasts)
        outcomes=[]
        known={}
        for number,i in enumerate(clicks):
            row=rows[i]
            next_i=clicks[number+1] if number+1<len(clicks) else len(rows)
            before=board(i)
            after=board(next_i) if next_i<len(rows) else end
            origin=(248-n*48)//2
            cell=(row["params"]["y"]-origin)//48*n+(row["params"]["x"]-origin)//48
            predicted=by_frame.pop(row["frame"],None)
            if predicted is not None:
                assert row["ns"]<predicted["made_ns"]<int(row["input"]["pointer"]["start_ns"])
                assert predicted["cell"]==cell and predicted["before"]==before and predicted["effect"]==known[cell]
                assert predicted["expected"]==before^known[cell]
                last = None
                confirmation = None
                for j in range(i+1,min(next_i+1,len(rows))):
                    board(j)
                    state = settled[rows[j]["image"]]
                    if state==last==after:
                        confirmation = rows[j]
                        break
                    last=state
                lead_ms = None
                if confirmation is not None:
                    lead_ms = round((confirmation["ns"] - predicted["made_ns"]) / 1e6, 1)
                outcomes.append({
                    "frame": row["frame"],
                    "cell": cell,
                    "expected": predicted["expected"],
                    "changed_tiles": predicted["effect"].bit_count(),
                    "exact": predicted["expected"] == after,
                    "before_picture": row["image"],
                    "confirmation_picture": confirmation["image"] if confirmation else None,
                    "ahead_of_two_confirming_pictures_ms": lead_ms,
                })
            known[cell]=before^after
        assert not by_frame
    ahead=[p["ahead_of_two_confirming_pictures_ms"] for p in outcomes
           if p["exact"] and p["ahead_of_two_confirming_pictures_ms"] is not None]
    return {"made_before_input":len(outcomes),"exact_entire_boards":sum(p["exact"] for p in outcomes),
            "timed_confirmations":len(ahead),
            "median_lead_ms":round(median(ahead),1) if ahead else None,"moves":outcomes}


def check():
    spec=json.loads((HERE.parent/"protocol.json").read_bytes())
    protocol=json.loads((HERE/"protocol.json").read_bytes())
    identity=json.loads((HERE/"identity.json").read_bytes())
    reader=revised().TogglePuzzle
    previous=json.loads((HERE.parent/"external-results.json").read_bytes())
    statuses=json.loads((HERE/"status-reads.json").read_bytes())
    output={}
    for name,n,group,index in CASES:
        folder=HERE/name
        result=check_case(folder,n,spec,identity,fixture=protocol[group][index],controller=reader)
        label=statuses[name]
        assert sha256((folder/"status-after.png").read_bytes()).hexdigest()==label["sha256"]
        assert (label["moves"], label["completed"])==(result["clicks"],result["cells"]==result["final_lit"])
        result["predictions"]=check_predictions(folder,n)
        if group=="repeat":
            original=next(v for v in previous if v["board"]==result["board"])
            result["opening_comparison"]=compare_printed_openings(HERE.parent/f"{n}x{n}",folder,n)
            result["first_trial"]={"clicks":original["clicks"],"final_lit":original["final_lit"]}
        output[name]=result
    return output


if __name__=="__main__":
    print(json.dumps(check(),indent=2))
