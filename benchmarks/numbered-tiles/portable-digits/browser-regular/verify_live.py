"""Independently reread every fresh game's picture and check each move against the next picture."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import tarfile

from PIL import Image


def read(path):
    return json.loads(path.read_bytes())


def ink_rows(jpeg, side, width, y0):
    image=Image.open(BytesIO(jpeg)).convert("L").resize((width,700),Image.Resampling.BOX)
    out=[]
    for row in range(side):
        for col in range(side):
            x=width//2-24*(side-1)+col*48
            y=y0+row*48
            tile=image.crop((x-15,y-14,x+16,y+15))
            lo,hi=tile.getextrema()
            if hi-lo<40:
                out.append(0)
            else:
                mask=tile.point([255 if p<(hi+lo)/2 else 0 for p in range(256)])
                out.append(int.from_bytes(mask.convert("1").tobytes(),"big"))
    return out


def reference(jpeg, side, width):
    image=Image.open(BytesIO(jpeg)).convert("L").resize((width,700),Image.Resampling.BOX)
    x=width//2-24*(side-1)
    spans=[]
    for y in range(180,265):
        if min(image.getpixel((c,y)) for c in range(x-8,x+9))>=80:
            continue
        if not spans or spans[-1][-1]+1!=y:
            spans.append([])
        spans[-1].append(y)
    valid=[s for s in spans if 6<=len(s)<=20]
    y0=round((valid[0][0]+valid[0][-1])/2)
    glyphs=ink_rows(jpeg,side,width,y0)
    assert glyphs[-1]==0 and len(set(glyphs))==side*side
    return y0,glyphs[:-1]


def decode(jpeg, side, width, y0, glyphs):
    board=[]
    for ink in ink_rows(jpeg,side,width,y0):
        if not ink:
            board.append(0)
            continue
        scores=sorted(((ink^g).bit_count()/max(1,(ink|g).bit_count()),i+1) for i,g in enumerate(glyphs))
        board.append(scores[0][1] if scores[0][0]<.19 and scores[1][0]-scores[0][0]>.075 else -1)
    return board


REGISTERED_BOARDS = {3: (623017, 840), 4: (481279, 800)}


def game(directory, name, identity, boards=REGISTERED_BOARDS):
    receipt=read(directory/name/"result.json")
    role,side_text=name.split("-");side=int(side_text)
    seed,width=boards[side]
    assert (receipt["role"],receipt["side"],receipt["seed"],receipt["width"],receipt["notebook"])==(role,side,seed,width,identity[role])
    ref=(directory/f"reference-{side}-{width}.jpg").read_bytes()
    y0,glyphs=reference(ref,side,width)
    rows=[json.loads(line) for line in (directory/name/"turns.jsonl").read_bytes().splitlines()]
    assert 0<len(rows)==receipt["turns"]<=350
    expected=None
    failures=[]
    verified_moves=0
    moved=False
    cache={}
    for i,row in enumerate(rows):
        assert row["frame"]==12+4*i and abs(row["seconds"]-row["frame"]/20)<.0001
        key=row["jpeg"]
        if key not in cache:
            data=(directory/name/"pictures"/(key+".jpg")).read_bytes()
            assert sha256(data).hexdigest()==key
            cache[key]=decode(data,side,width,y0,glyphs)
        board=cache[key]
        assert board==row["board"]
        if sorted(board)!=list(range(side*side)):
            failures.append("unread game position")
        if expected is not None:
            if board!=expected:
                failures.append("applied control led to another board")
            elif moved:
                verified_moves+=1
        if row["previous"].get("error") or row["previous"].get("ok") is False or row["previous"].get("dropped"):
            failures.append("organizer input failure")
        expected=board.copy();moved=False
        action=row["action"]
        if action["tool"]=="click":
            p=action["params"]
            col=round((p["x"]-width//2+24*(side-1))/48)
            line=round((p["y"]-y0)/48)
            if not (0<=col<side and 0<=line<side and 0 in board):
                failures.append("click outside the playable grid")
                continue
            cell=line*side+col;blank=board.index(0)
            if abs(col-blank%side)+abs(line-blank//side)!=1:
                failures.append("click not adjacent to the blank")
                continue
            assert row.get("clicked_cell")==cell
            expected[cell],expected[blank]=expected[blank],expected[cell]
            moved=True
        elif action["tool"]!="skip":
            failures.append("unexpected control")
    done=rows[-1]["board"]==[*range(1,side*side),0] and rows[-1]["action"]["tool"]=="skip"
    assert done==receipt["finished"] and rows[-1]["board"]==receipt["final"] and rows[0]["board"]==receipt["initial"]
    if done:
        assert verified_moves==receipt["legal_moves"]
    return dict(seed=seed,side=side,turns=len(rows),moves_seen_in_next_picture=verified_moves,distinct_pictures=len(cache),
                finished=done,first_picture=rows[0]["jpeg"],last_picture=rows[-1]["jpeg"],
                problems=sorted(set(failures+receipt["problems"])),game_s=receipt["game_s"])


def check(directory, identity, boards=REGISTERED_BOARDS):
    games={name:game(directory,name,identity,boards) for name in ("parent-3","candidate-3","candidate-4","parent-4")}
    for side in (3,4):
        a=read(directory/f"parent-{side}/result.json")
        b=read(directory/f"candidate-{side}/result.json")
        assert a["initial"]==b["initial"]
    return dict(games=games,met_fresh_criteria=all(games[f"candidate-{s}"]["finished"] for s in (3,4))
                and all(not g["problems"] for g in games.values()))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory",type=Path);cli.add_argument("identities",type=Path)
    args=cli.parse_args()
    print(json.dumps(check(args.directory,read(args.identities)),indent=2))
