"""Verify every click by independently reading numbered tiles in the organizer camera."""
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "arrow-direction"
CASES = run_path(str(HERE/"play.py"))["CASES"]
BRIEF = run_path(str(HERE/"play.py"))["BRIEF"]


def read(path):
    return json.loads(path.read_bytes())


def save(path, obj):
    path.write_text(json.dumps(obj,indent=2)+"\n")


def expected_line(board, end, side):
    """Move the clicked run one cell toward the gap and keep every other label."""
    gap = board.index(0)
    gr,gc = divmod(gap,side)
    er,ec = divmod(end,side)
    if gap==end or (gr!=er and gc!=ec):
        return None
    dy,dx = (er>gr)-(er<gr),(ec>gc)-(ec<gc)
    length = abs(er-gr)+abs(ec-gc)
    line = [(gr+i*dy)*side+gc+i*dx for i in range(length+1)]
    after = board.copy()
    for a,b in zip(line,line[1:]):
        after[a] = board[b]
    after[end] = 0
    return after,length


def score(game, case, role, glyphs, reader, *, clock_seconds=None):
    side,seed,clock = CASES[case]
    if clock_seconds is not None:
        clock = clock_seconds
    record, = read(game/"gga_run_details.json")["per_game_results"]
    status = read(game/"practice.json")
    turns = [json.loads(s) for s in (game/"turns.jsonl").read_text().splitlines()]
    pictures = read(game/"pictures.json")
    identity = read(HERE/"release.json") if role=="previous" else read(HERE/"builds.json")["trial"]
    assert read(game/"notebook/listening.json")["notebook_sha256"]==status["notebook_sha256"]==identity["notebook"]
    assert record["status"]=="ok" and record["elapsed_s"]==status["game_s"]==clock
    assert record["steps"]==status["steps"]==len(turns)==len(pictures)
    assert not status["agent_errors"] and not record["action_errors"]
    assert pictures[0]["info"]["controls"]==BRIEF and "game_id" not in pictures[0]["info"]
    receipts={t["frame"]:u["previous"] for t,u in zip(turns,turns[1:])}

    @lru_cache(maxsize=None)
    def decode(key):
        data = (game/"pictures"/(key+".jpg")).read_bytes()
        assert sha256(data).hexdigest()==key
        found = reader["decode"](data,side,840,glyphs)
        return found if sorted(found)==list(range(side*side)) else None

    pending = initial = state = won = None
    goal = [*range(1,side**2),0]
    clicks = obscured = 0
    faults,events = [],[]
    for view,turn in zip(pictures,turns,strict=True):
        now,frame = turn["seconds"],turn["frame"]
        assert (view["seconds"],view["frame"],view["image"])==(now,frame,turn["image_sha256"])
        board = decode(view["image"])
        if board is None:
            obscured += 1
        elif initial is None:
            initial=state=board
        elif board!=state:
            if pending is None or board!=pending["expected"]:
                faults.append(dict(frame=frame,error="board changed without its exact requested shift",board=board))
            else:
                ack = receipts.get(pending["frame"],{})
                if not (ack.get("tool")=="click" and ack.get("ok") and
                        pending["frame"]<=ack["run_frame"]<=frame):
                    faults.append(dict(frame=frame,error="missing click receipt"))
                events.append(dict(board_frame=frame,seconds=now,from_board=state,board=board,
                                   clicked=pending["cell"],click_frame=pending["frame"],
                                   tiles=pending["tiles"],run_frame=ack.get("run_frame")))
                state,pending = board,None
        if board==goal and won is None:
            won=now
        if turn["tool"]=="skip":
            continue
        if turn["tool"]!="click" or board is None or state!=board or pending is not None or won is not None:
            faults.append(dict(frame=frame,error="input without a settled board or outstanding click"))
            continue
        clicks+=1
        x,y=turn["params"]["x"],turn["params"]["y"]
        first_x,first_y=420-24*(side-1),glyphs[0]
        col,row=round((x-first_x)/48),round((y-first_y)/48)
        if not (0<=col<side and 0<=row<side and abs(x-first_x-col*48)<22 and abs(y-first_y-row*48)<22):
            faults.append(dict(frame=frame,error="click outside measured tile"))
            continue
        cell=row*side+col
        outcome=expected_line(board,cell,side)
        if outcome is None:
            faults.append(dict(frame=frame,error="click was not aligned with empty cell"))
            continue
        following,length=outcome
        pending=dict(cell=cell,expected=following,tiles=length,frame=frame)
    assert initial is not None and initial!=goal
    return dict(side=side,seed=seed,clock_s=clock,notebook=status["notebook_sha256"],initial=initial,final=state,
                won_s=won,clicks=clicks,confirmed_clicks=len(events),multi_clicks=sum(e["tiles"]>1 for e in events),
                tile_shifts=sum(e["tiles"] for e in events),unconfirmed_at_clock=pending is not None,
                unreadable_decisions=obscured,turns=len(turns),refused=status["refused"],dropped=status["dropped"],
                faults=faults), events


def measure(live, refs, sdk, source, output):
    sys.path[:0]=[str(sdk),str(source)]
    reader = run_path(str(HERE.parent/"portable-digits/browser-regular/original_fixture.py"))
    template = run_path(str(BASE/"measure.py"))["template"]
    glyphs = {side:template(refs,side,reader) for side in (3,4)}
    output.mkdir(exist_ok=True)
    rows={}
    for case,(side,_,_) in CASES.items():
        for role in ("previous","trial"):
            name=case+"-"+role
            game=live/name/"game"
            if not (game/"pictures.json").exists():
                continue
            row,events=score(game,case,role,glyphs[side],reader)
            rows[name]=row
            save(output/(name+".json"),events)
            print(name,"win",row["won_s"],"clicks",row["clicks"],"multi",row["multi_clicks"],"faults",row["faults"][:2])
    result=dict(games=rows)
    if len(rows)==6:
        for case in CASES:
            assert rows[case+"-trial"]["initial"]==rows[case+"-previous"]["initial"]
        previous,trial = ([rows[case+"-"+role] for case in ("fresh-three","fresh-four")] for role in ("previous","trial"))
        a,b=(sum(g["clicks"] for g in games) for games in (previous,trial))
        result.update(previous_fresh_clicks=a,trial_fresh_clicks=b,saved_percent=round(100*(a-b)/a,2),
                      clock_win=rows["clock-trial"]["won_s"] is not None,
                      both_finished_fresh=all(g["won_s"] is not None for g in previous+trial),
                      fresh_pass=all(g["won_s"] is not None for g in trial) and 100*b<=85*a,
                      clean=all(not g["faults"] and not g["refused"] and not g["dropped"] for g in rows.values()))
    save(output/"results.json",result)
    return result

if __name__=="__main__":
    measure(*(Path(arg).resolve() for arg in sys.argv[1:]))
