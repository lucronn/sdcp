"""Remeasure pictured boards, returned decisions, physical input receipts and click effects."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import tarfile
from types import SimpleNamespace

import numpy as np
from PIL import Image

from tile_toggle import TogglePuzzle

HERE = Path(__file__).resolve().parent
PITCH = 48


def board_state(image, n):
    """Sample four rectangles inside each tile, away from the center icon and border."""
    gray = np.asarray(image.convert("L"))
    assert gray.shape == (248, 248)
    origin = (248 - n*PITCH)//2
    value = 0
    for row in range(n):
        for col in range(n):
            x, y = origin + col*PITCH, origin + row*PITCH
            fills = sorted(float(np.median(gray[y+dy:y+dy+5,x+dx:x+dx+5]))
                           for dx in (6,36) for dy in (13,30))
            if fills[2] <= 106:
                continue
            if fills[1] < 224:
                raise ValueError("An independently sampled tile has an ambiguous fill")
            value |= 1 << (row*n+col)
    return value


def check_case(folder, n, spec, identity, *, fixture=None, controller=TogglePuzzle):
    fixture = fixture or spec["boards"][n-3]
    assert fixture.startswith(f"{n}x{n}") and (folder/"launch-url.txt").read_text().strip() == spec["source"]+"#"+fixture
    viewport = json.loads((folder/"viewport.json").read_bytes())
    assert [viewport["columns"], viewport["rows"]] == [n, n]
    with tarfile.open(folder/"take1.tar.gz") as tape:
        def contents(name):
            return tape.extractfile("take1/"+name).read()

        def picture(name):
            return Image.open(BytesIO(contents(name))).convert("RGB")

        rows=[json.loads(line) for line in contents("turns.jsonl").splitlines()]
        result=json.loads(contents("result.json"))
        meta=json.loads(contents("meta.json"))
        assert meta["agent_sha256"]==identity["candidate_agent"] and meta["helper_sha256"]==identity["module"]
        info=meta["info"]
        assert (info["controls"],info["description"])==(spec["controls"],spec["description"])
        assert (info["width"],info["height"])==(248,248) and meta["board"]==viewport["board"]
        assert meta["status"]==viewport["status"] and meta["click_limit"]==2*n*n
        assert result["observations"]==len(rows) and result["release"]["emissions"]==0 and "error" not in result
        policy=controller(True)
        taps=[]
        commands=[]
        images={}
        last_seq=-1
        for i,row in enumerate(rows):
            digest=row["image"]
            if digest not in images:
                jpeg=contents("pictures/"+digest+".jpg")
                assert sha256(jpeg).hexdigest()==digest
                images[digest]=Image.open(BytesIO(jpeg)).convert("RGB")
            image=images[digest]
            source=int(row["source_frame"])
            assert 0 < source <= row["frame"] and row["surface"]==meta["surface"] and row["view"]==rows[0]["view"]
            if i:
                before=rows[i-1]
                assert before["frame"] < row["frame"] and before["ns"] < row["ns"]
                assert row["last_action"]=={"tool":before["tool"],"ok":True,"frame":row["frame"]}
                if "input" in before:
                    assert int(before["input"]["up"]["end_ns"]) < row["ns"]
            obs=SimpleNamespace(info=info,frame=row["frame"],elapsed_s=row["elapsed_s"],last_action=row["last_action"])
            tool,params=policy.decide(image,obs)
            assert (tool,params)==(row["tool"],row["params"])
            commands.append([row["frame"],tool,params])
            if tool=="skip":
                assert "input" not in row
                continue
            if "unissued" in row:
                assert i==len(rows)-1 and row["unissued"]=="click limit" and len(taps)==2*n*n
                assert "input" not in row
                continue
            p=row["input"]
            x,y=params["x"],params["y"]
            origin=(248-n*PITCH)//2
            col,rem_x=divmod(x-origin,PITCH)
            line,rem_y=divmod(y-origin,PITCH)
            assert 0<=col<n and 0<=line<n and abs(rem_x-PITCH/2)<=1 and abs(rem_y-PITCH/2)<=1
            assert p["point"]==[meta["board"][0]+x,meta["board"][1]+y]
            assert max(abs(a-b) for a,b in zip(p["point"],p["cursor"],strict=True))<1.5
            motion,down,up=[p[k] for k in ("pointer","down","up")]
            assert last_seq < motion["seq"] < down["seq"] < up["seq"] and down["emissions"]==up["emissions"]==2
            assert row["ns"] < int(motion["start_ns"]) <= int(motion["end_ns"]) <= p["before_down_ns"]
            assert p["before_down_ns"] < int(down["start_ns"]) <= int(down["end_ns"]) < int(up["start_ns"]) <= int(up["end_ns"])
            last_seq=up["seq"]
            taps.append((line*n+col,board_state(image,n)))
        assert last_seq<result["release"]["seq"]
        initial=board_state(images[rows[0]["image"]], n)
        end=board_state(picture("board-after.png"),n)
        effects={}
        for i,(cell,start) in enumerate(taps):
            later=taps[i+1][1] if i+1<len(taps) else end
            changed=start^later
            assert changed & (1<<cell)
            assert all(abs(j%n-cell%n)<=1 and abs(j//n-cell//n)<=1 for j in range(n*n) if changed & (1<<j))
            if cell in effects:
                assert effects[cell]==changed
            effects[cell]=changed
        assert len(taps)==result["clicks"] and initial!=(1<<(n*n))-1
        assert initial==(taps[0][1] if taps else end)
        assert result["stop"] in ("participant idle","click limit")
        assert contents("status-after.png")== (folder/"status-after.png").read_bytes()
        assert contents("status-before.png")== (folder/"status-before.png").read_bytes()
        for role in ("parent","candidate"):
            packed=json.loads((folder/(role+"-replay.json")).read_bytes())
            assert packed["agent_sha256"]==identity[role+"_agent"] and packed["role"]==role
            if role=="parent":
                assert packed["module_sha256"]==identity.get("previous_module")
                parent=packed["opening"]
                first=next((i for i,a in enumerate(commands) if a[1]=="click"),len(commands)-1)
                assert len(parent)==first+1 and [x[0] for x in parent]==[x[0] for x in commands[:first+1]]
            else:
                assert packed["module_sha256"]==identity["module"]
                assert packed["decision_count"]==len(rows) and packed["click_requests"]==sum(a[1]=="click" for a in commands)
                assert packed["opening"]==commands[:len(packed["opening"])]
    return {"board":fixture,"cells":n*n,"dark_at_start":n*n-initial.bit_count(),"clicks":len(taps),
            "different_cells_tested":len(effects),"repeat_clicks":len(taps)-len(effects),
            "final_lit":end.bit_count(),"met_target":end.bit_count()==n*n and len(taps)<=2*n*n,"observations":len(rows),
            "elapsed_s":round((rows[-1]["ns"]-rows[0]["ns"])/1e9,2),
            "parent_opening_actions":[step[1] for step in parent]}


def check():
    spec=json.loads((HERE/"protocol.json").read_bytes())
    identity=json.loads((HERE/"identity.json").read_bytes())
    assert identity["parent"]==spec["parent"] and sha256((HERE/"tile_toggle.py").read_bytes()).hexdigest()==identity["module"]
    reported=json.loads((HERE/"status-reads.json").read_bytes())
    results=[]
    for n in (3,4,5):
        folder=HERE/f"{n}x{n}"
        result=check_case(folder,n,spec,identity)
        label=reported[folder.name]
        assert label["sha256"]==sha256((folder/"status-after.png").read_bytes()).hexdigest()
        assert (label["moves"],label["completed"])==(result["clicks"],result["final_lit"]==result["cells"])
        results.append(result)
    return results


if __name__ == "__main__":
    print(json.dumps(check(),indent=2))
