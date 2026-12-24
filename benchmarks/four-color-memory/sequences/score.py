"""Reconstruct each round from the center counter, four lamp interiors and input receipts."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys

from PIL import Image
import polars as pl

_module_paths = sys.path.copy()
from capture import BENCH, CASES, HERE, IDS, SOURCE, TESTS, read
from stage import DESCRIPTION, PAD_CONTROLS
from verify import inspect_image
sys.path.insert(0, str(BENCH / "crate-pushing/goal-check"))
from roster import GAMES, compare_circuits, read_circuit
sys.path[:] = _module_paths


def clock_clean(game):
    render = game["render_stats"]
    cadence = game["cadence_stats"]
    return game["status"] == "ok" and not any(render[k] for k in (
        "input_timeouts", "hangs", "relaunch_reasons", "reader_lost", "observer_failures", "wall_capped_s"
    )) and not any(cadence[k] for k in ("refused", "replaced", "dropped", "relaunches", "reloads"))


def clicked_color(path, params):
    x, y = params["x"], params["y"]
    with Image.open(path) as image:
        r, g, b = image.getpixel((x, y))
    if r > b * 1.6 and g > b * 1.6:
        return "yellow"
    channels = sorted([(r,"red"),(g,"green"),(b,"blue")], reverse=True)
    return channels[0][1] if channels[0][0] > channels[1][0]*1.6 else "unread"


def intervals(frames):
    runs=[]
    for t, color in frames:
        if runs and runs[-1]["color"] == color and round(20*(t-runs[-1]["end"])) == 1:
            runs[-1]["end"] = t
        else:
            runs.append(dict(start=t,end=t,color=color))
    return runs


def rounds(timeline, clicks, first_seen):
    evidence=[]
    for level in range(1, max(first_seen, default=0)+1):
        if level not in first_seen or level-1 not in first_seen:
            break
        begin, end = first_seen[level-1], first_seen[level]
        played = [c for c in clicks if begin < c["applied_s"] <= end]
        if level == 1:
            played = played[1:]  # exclude the acknowledged start click
        until = played[0]["requested_s"] if played else end
        signals = intervals([(t,lights) for t,_,lights in timeline if begin <= t <= until])
        if level == 1:
            # The opening cycles through colors. A separate single cue ends at the final dark interval.
            signals = signals[-2:] if signals and signals[-1]["color"] == "none" else []
        else:
            # The digit changes during feedback for the preceding answer. Wait until that lamp goes dark.
            start = next((i for i,block in enumerate(signals) if block["color"]=="none"),len(signals))
            signals = signals[start:]
        cues = [s for s in signals if s["color"] != "none"]
        inputs = [c["color"] for c in played]
        same = ([s["color"] for s in cues] == inputs and len(inputs)==level and
                all(s["end"] > s["start"] and "+" not in s["color"] for s in cues))
        evidence.append(dict(counter=level,first_seen_s=end,cues=cues,clicks=played,matches=same))
    return evidence


def score(path, labels, identity, *, seconds=30):
    game, = read(path/"gga_run_details.json")["per_game_results"]
    practice = read(path/"practice.json")
    row, = pl.read_parquet(path/"submission.parquet").to_dicts()
    assert practice["gateway_row"] == row and row["score"] == game["normalized_score"]
    assert practice["raw_score"] == game["score"] and practice["notebook_sha256"] == identity
    packets = read(path/"pictures.json")
    turns = [json.loads(line) for line in (path/"turns.jsonl").read_text().splitlines()]
    info = packets[0]["info"]
    assert info["controls"] == PAD_CONTROLS and info["description"] == DESCRIPTION
    assert not {"title","genre","game_id"}.intersection(info)
    cache = {p.stem:inspect_image(p,labels) for p in (path/"pictures").glob("*.jpg")}
    timeline, clicks, camera, requested = [], [], [], []
    ack_clean = True
    for i,(turn,p) in enumerate(zip(turns,packets,strict=True)):
        assert p["frame"] == turn["frame"] and p["image"] == turn["image_sha256"]
        assert p["recent"][-1] == [p["seconds"],p["image"]]
        camera.extend(p["recent"])
        for t, key in p["recent"]:
            digit, lights = cache[key]
            timeline.append((t,None if digit=="unread" else int(digit),lights))
        if i:
            last = turns[i-1]
            ack = turn["previous"]
            applied = ack.get("run_frame")
            ok = (ack.get("ok") is True and ack.get("tool")==last["tool"] and
                  isinstance(applied,int) and last["frame"] < applied <= turn["frame"] and
                  not any(ack.get(k) for k in ("dropped","replaced","error","notice")))
            ack_clean &= ok
            if ok and last["tool"]=="click":
                color=clicked_color(path/"pictures"/(last["image_sha256"]+".jpg"),last["params"])
                clicks.append(dict(requested_s=last["seconds"],applied_s=applied/20,color=color,**last["params"]))
        if turn["tool"]=="click":
            requested.append(turn["seconds"])
    assert set(cache)=={key for _,key in camera}
    assert len(turns)==game["steps"]==practice["steps"]==game["cadence_stats"]["replies"]
    seen={}
    for a,b in zip(timeline,timeline[1:]):
        if a[1] is not None and a[1]==b[1] and round(20*(b[0]-a[0]))==1:
            seen.setdefault(a[1],a[0])
    receipts = rounds(timeline,clicks,seen)
    ticks = seconds * 20
    complete = (ack_clean and clock_clean(game) and game["picture_stats"]["drawn"]==ticks and
                [p["frame"] for p in packets]==list(range(4,ticks,4)) and
                [round(t*20) for t,_ in camera]==list(range(1,ticks-3)) and
                game["elapsed_s"]==seconds and not practice["agent_errors"] and not game["action_errors"] and not game["dropped"])
    return dict(seed=game["seed"],notebook=identity,turns=len(turns),pictures=len(camera),
                unread=sum(digit is None for _,digit,_ in timeline),pictured_peak=max(seen,default=None),
                first_seen_s={str(k):v for k,v in seen.items()},rounds=receipts,accepted_clicks=clicks,
                requested_clicks=len(requested),raw_score=game["score"],organizer_row=row,clean=bool(complete)), camera


def host(folder, case):
    h = read(folder/"host.json")
    assert (h["case"],h["os"],h["arch"],h["source"],h["notebooks"]) == (case,"Linux","x86_64",SOURCE,IDS)
    pins = read(BENCH/"submission-output/public-roster/hosted-linux/inputs.json")
    assert h["kit"] == pins["commit"] and h["files"]==len(pins["files"])
    first, second = h["schedule"]
    assert first["role"]==("release" if case=="stock" else CASES[case]["first"])
    assert first["start"]<first["end"]<=second["start"]<second["end"] and {first["role"],second["role"]}==set(IDS)
    for role, n in zip(("release","trial"),TESTS,strict=True):
        log=(folder/(role+"-tests.log")).read_text()
        assert f"Ran {n} tests" in log and "skipped" not in log and log.rstrip().endswith("OK")
    return h["run"]


def measure(root, labels):
    games={}
    for case in CASES:
        folder=root/case
        run=host(folder,case)
        scores,feeds={},{}
        for role in IDS:
            path=folder/(case+"-"+role)
            assert read(path/"notebook/listening.json")["notebook_sha256"]==IDS[role]["notebook"]
            scores[role],feeds[role]=score(path,labels,IDS[role]["notebook"])
            practice=read(path/"practice.json")
            assert (practice["practice_date"],practice["practice_seed_salt"])==(CASES[case]["day"],CASES[case]["salt"])
        old,new=scores["release"],scores["trial"]
        assert old["seed"]==new["seed"]
        matches = sum(a==b for a,b in zip(feeds["release"][:4],feeds["trial"][:4]))
        passed=(old["clean"] and new["clean"] and matches==4 and new["pictured_peak"] is not None and
                old["pictured_peak"] is not None and new["pictured_peak"]>old["pictured_peak"] and
                len(new["rounds"])>=2 and new["rounds"][1]["matches"])
        games[case]=dict(run=run,opening_pictures_matched=matches,**scores,passed=passed)
    assert len({g["trial"]["seed"] for g in games.values()})==len(CASES)
    folder=root/"stock"
    stockrun=host(folder,"stock")
    circuits={}
    for role in IDS:
        path=folder/("stock-"+role)
        assert read(path/"notebook/listening.json")["notebook_sha256"]==IDS[role]["notebook"]
        circuit=read_circuit(path,IDS[role]["notebook"],raw=True)
        for game in read(path/"gga_run_details.json")["per_game_results"]:
            circuit[game["game_id"]][1]["clean"] &= clock_clean(game) and game["picture_stats"]["drawn"]==600
        circuits[role]=circuit
    comparisons=compare_circuits(circuits["release"],circuits["trial"])
    stock=dict(run=stockrun,games=comparisons,passed=all(comparisons[n]["qualifies"] for n in GAMES))
    return dict(games=games,stock=stock,qualified=stock["passed"] and all(g["passed"] for g in games.values()))


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("games",type=Path)
    cli.add_argument("output",type=Path)
    a=cli.parse_args()
    result=measure(a.games,read(HERE/"digits.json"))
    a.output.write_text(json.dumps(result,indent=2)+"\n")
    print({k:g["passed"] for k,g in result["games"].items()},"stock",result["stock"]["passed"])
