"""Compare original game clocks, opening pixels, keys and pictured progress."""
import json
from pathlib import Path
import sys

from play import CASES, PARENT, HERE, read, put


def compare(root, study):
    pins = {role:read(folder/"release.json")["notebook"] for role,folder in (("previous",PARENT),("trial",study))}
    games, timelines, ordinary = {}, {}, {}
    for case in CASES:
        for role in pins:
            path = root/(case+"-"+role)
            result, trace = read(path/"result.json"), read(path/"timeline.json")
            frames = [r["frame"] for r in trace]
            assert frames == sorted(set(frames)) and result["replies"]==len(frames)
            assert result["opening"]==trace[0]["picture"] and result["notebook"]==pins[role]
            assert set(result["missing"])==set(range(4,result["seconds"]*20,4))-set(frames)
            assert result["first_control"]==next((r for r in trace if r["key"]),None)
            expected_keys = [r["key"] for r in trace if r["key"]]
            assert sum(result["keys"].values()) == len(expected_keys)
            if result.get("win"):
                r = result["win"]
                i = frames.index(r["frame"])
                assert trace[i]["board"]==trace[i+1]["board"]=={"won": True}
                assert trace[i+1]["frame"]==r["frame"]+4 and trace[i]["picture"]==r["picture"]
            games[case+"-"+role] = result
            timelines[case+"-"+role] = trace
        before,after = (games[case+"-"+role] for role in pins)
        assert before["opening"] == after["opening"] and before["seed"]==after["seed"]
    before,after = (timelines["arrows-"+r] for r in pins)
    a,b = ({r["frame"]:r for r in rows} for rows in (before,after))
    common = sorted(a.keys() & b.keys())
    ordinary = dict(same_picture_and_action=sum((a[i]["picture"],a[i]["key"])==(b[i]["picture"],b[i]["key"]) for i in common),
                    comparable=len(common), first_difference=next(({"previous":a[i],"trial":b[i]} for i in common
                    if (a[i]["picture"],a[i]["key"])!=(b[i]["picture"],b[i]["key"])), None))
    left,right = (timelines[case+"-trial"] for case in ("walk","reverse"))
    a,b = ([r for r in rows if r["key"]] for rows in (left,right))
    translation = {"d":"right","s":"down","a":"left","w":"up"}
    inverse = {"a":"right","w":"down","d":"left","s":"up"}
    pairs = []
    for l,r in zip(a,b):
        pairs.append(dict(left_frame=l["frame"],right_frame=r["frame"],left_key=l["key"],right_key=r["key"],
                          left_picture=l["picture"],right_picture=r["picture"],
                          left_direction=translation.get(l["key"]),right_direction=inverse.get(r["key"])))
    switched = sum(row["left_picture"]==row["right_picture"] and row["left_direction"] is not None and
                   row["left_direction"]==row["right_direction"] and row["left_key"]!=row["right_key"] for row in pairs)
    numbers = games["numbers-trial"]
    score = numbers["highest_agreeing_counters"]
    ok = (numbers["moves"]["move_outcomes"].get("verified",0)>=10 and score is not None and score[1]>0
          and games["walk-trial"]["win"] is not None and games["reverse-trial"]["win"] is not None and switched>0
          and all(not any(r["errors"].values()) for r in games.values()))
    return dict(games=games, ordinary_arrows=ordinary,
                same_pictured_direction=dict(identical_pictures_with_switched_key=switched,
                                             original_keys=len(a), reversed_keys=len(b), pairs=pairs),
                passed_new_game_requirements=ok)


if __name__=="__main__":
    root, study, output = map(Path,sys.argv[1:])
    put(output,compare(root,study))
