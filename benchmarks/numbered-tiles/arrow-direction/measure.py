"""Score only visible numbered boards against an independently rendered reference."""
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import sys
from PIL import Image

HERE = Path(__file__).resolve().parent
DIRECTIONS = {"ArrowRight": (0,1), "ArrowLeft": (0,-1), "ArrowUp": (-1,0), "ArrowDown": (1,0)}


def read(path):
    return json.loads(path.read_bytes())


def template(live, side, reader, *, folder=None, cells=None):
    folder = live / f"reference-{side}/game" if folder is None else folder
    cells = side**2 if cells is None else cells
    opening = read(folder / "pictures.json")[0]["image"]
    jpeg = (folder / "pictures" / (opening + ".jpg")).read_bytes()
    assert sha256(jpeg).hexdigest() == opening
    image = Image.open(BytesIO(jpeg)).convert("L").resize((840,700), Image.Resampling.BOX)
    x = 420 - 24 * (side-1)
    spans = []
    for y in range(180,265):
        if min(image.getpixel((i,y)) for i in range(x-8,x+9)) < 80:
            if not spans or y != spans[-1][-1] + 1:
                spans.append([])
            spans[-1].append(y)
    line = next(v for v in spans if 6 <= len(v) <= 20)
    y = round((line[0] + line[-1])/2)
    reference = y, reader["labels"](jpeg, side, 840, y)
    assert reader["decode"](jpeg,side,840,reference) == [*range(1,cells),0]
    return reference


def score(folder, side, pref, role, glyphs, reader, *, study=HERE, cells=None, seconds=30):
    cells = side**2 if cells is None else cells
    game = folder / "game"
    practice = read(game / "practice.json")
    official, = read(game / "gga_run_details.json")["per_game_results"]
    listener = read(game / "notebook/listening.json")
    pin = read(study / ("release.json" if role=="selected" else "builds.json"))
    assert listener["notebook_sha256"] == practice["notebook_sha256"] == (pin if role=="selected" else pin["trial"])["notebook"]
    assert official["status"] == "ok" and official["action_errors"] == practice["agent_errors"] == 0
    assert official["elapsed_s"] == practice["game_s"] == seconds
    return score_camera(game, side, pref, role, glyphs, reader, practice, official, cells)


def score_camera(game, side, pref, role, glyphs, reader, practice, official, cells):
    """Read legal swaps and their receipts after the caller verifies this episode's identity."""
    turns = [json.loads(l) for l in (game / "turns.jsonl").read_text().splitlines()]
    camera = read(game / "pictures.json")
    assert len(camera) == len(turns) == official["steps"] == practice["steps"]
    receipts = {a["frame"]: b["previous"] for a,b in zip(turns,turns[1:])}
    @lru_cache(maxsize=None)
    def board_for(key):
        data = (game / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(data).hexdigest() == key
        found = reader["decode"](data, side, 840, glyphs)
        return found if sorted(found) == list(range(cells)) else None

    goal = [*range(1,cells),0]
    moves, faults, pending = [], [], []
    initial = last = win = None
    uncertain = 0
    for view, turn in zip(camera, turns, strict=True):
        assert (view["image"],view["frame"]) == (turn["image_sha256"],turn["frame"])
        assert "game_id" not in (view["info"] or {})
        board = board_for(view["image"])
        if board is None:
            uncertain += 1
        elif initial is None:
            initial = last = board
            if pending or win is not None:
                faults.append("unreadable opening before input")
        elif last != board:
            a,b = last.index(0), board.index(0)
            dr,dc = b//side-a//side,b%side-a%side
            check = last.copy()
            check[a],check[b] = check[b],check[a]
            if abs(dr)+abs(dc) != 1 or board != check:
                faults.append(f"nonadjacent or multi-tile change at {turn['frame']}")
            def matching(action):
                tool,params = action["tool"],action["params"]
                receipt = receipts.get(action["frame"], {})
                if not (receipt.get("ok") and receipt.get("tool")==tool and
                        action["frame"] <= receipt["run_frame"] <= turn["frame"]):
                    return False
                if pref == "click":
                    x,y = 420-24*(side-1)+(b%side)*48, glyphs[0]+(b//side)*48
                    return tool=="click" and abs(x-params["x"])<22 and abs(y-params["y"])<22
                sense = 1 if pref == "gap" else -1
                return tool=="press_key" and DIRECTIONS.get(params.get("key"))==(sense*dr,sense*dc)
            causing = [t for t in pending if matching(t)]
            if len(causing) != 1:
                faults.append(f"{len(causing)} matching actions at {turn['frame']}")
            moves.append(dict(seconds=turn["seconds"], frame=turn["frame"], before=last, after=board,
                              action_frame=causing[0]["frame"] if len(causing)==1 else None,
                              key=causing[0]["params"].get("key") if len(causing)==1 else None))
            last = board
            pending.clear()
        if board == goal and win is None:
            win = turn["seconds"]
        if turn["tool"] != "skip":
            if (pref=="click" and turn["tool"]!="click") or (pref!="click" and
                (turn["tool"]!="press_key" or turn["params"].get("key") not in DIRECTIONS)):
                faults.append(f"undocumented control at {turn['frame']}")
            if win is not None:
                faults.append(f"action after pictured win at {turn['frame']}")
            pending.append(turn)
    assert initial is not None and initial!=goal
    return dict(side=side,preference=pref,role=role,notebook=practice["notebook_sha256"],
                turns=len(turns),tools=dict(Counter(t["tool"] for t in turns)),
                dropped=practice["dropped"],refused=practice["refused"],unreadable_decisions=uncertain,
                initial=initial,final=last,won_s=win,confirmed_swaps=len(moves),
                first_swap=moves[0] if moves else None, faults=faults), moves


def main(live, sdk, source, output):
    sys.path[:0] = [str(sdk),str(source)]
    reader = run_path(str(HERE.parent / "portable-digits/browser-regular/original_fixture.py"))
    output.mkdir(exist_ok=True)
    summary = {}
    for side in (3,4):
        glyphs = template(live,side,reader)
        for pref in (["tile","gap","click"] if side==3 else ["tile","gap"]):
            for role in ("selected","trial"):
                key = f"{side}-{pref}-{role}"
                folder = live / key
                if not (folder/"game/practice.json").exists() or not (folder/"game/pictures.json").exists():
                    continue
                row, moves = score(folder,side,pref,role,glyphs,reader)
                summary[key] = row
                (output / (key+".json")).write_text(json.dumps(moves,separators=(",",":"))+"\n")
    result = dict(games=summary)
    if len(summary)==10:
        assert all(len({tuple(v["initial"]) for v in summary.values() if v["side"]==side})==1 for side in (3,4))
        def decisions(role):
            return [json.loads(l) for l in (live/f"3-click-{role}/game/turns.jsonl").read_text().splitlines()]
        a,b = decisions("selected"), decisions("trial")
        def action(t):
            return t["frame"], t["tool"], t["params"]
        result["click_control"] = dict(selected=len(a),trial=len(b),
            matching_actions=sum(action(x)==action(y) for x,y in zip(a,b)),
            matching_pictures=sum(x["frame"]==y["frame"] and x["image_sha256"]==y["image_sha256"] for x,y in zip(a,b)))
        trial = [v for v in summary.values() if v["role"]=="trial" and v["preference"]!="click"]
        result["keyboard_passed"] = all(v["won_s"] and v["final"]==[*range(1,v["side"]**2),0]
            and not v["faults"] and not v["dropped"] and not v["refused"] for v in trial)
        click = [summary["3-click-"+role] for role in ("selected","trial")]
        result["click_passed"] = (result["click_control"] == dict(selected=149,trial=149,matching_actions=149,matching_pictures=149)
                                  and all(v["won_s"] and not v["faults"] for v in click))
    (output / "results.json").write_text(json.dumps(result,indent=2)+"\n")
    for k,v in summary.items():
        print(k, v["won_s"], v["confirmed_swaps"], v["unreadable_decisions"], v["faults"][:2])


if __name__ == "__main__":
    main(*(Path(s).resolve() for s in sys.argv[1:]))
