"""Reconcile the participant's keys, organizer receipts and photographed outcomes."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys

from PIL import Image
import polars as pl
from play import BENCH, CASES, SENTENCES, NUMBER_CASES, DATE, read, put

# The referee knows the fixture's physical keys. Neither these tables nor the scorer enter the notebook.
KEYS = {"arrows":{"Arrow"+d:d for d in ("Left","Right","Up","Down")},
        "numbers":{"l":"Right","j":"Down","h":"Left","k":"Up"},
        "walk":{"d":"Right","s":"Down","a":"Left","w":"Up"},
        "reverse":{"a":"Right","w":"Down","d":"Left","s":"Up"}}


def measure(game, out, case, notebook, kit, wording):
    sys.path.insert(0, str(kit))
    check = run_path(str(BENCH / "animated-number-merge/check.py"))
    practice = read(game/"practice.json")
    raw = [json.loads(line) for line in (game/"turns.jsonl").read_bytes().splitlines()]
    pictures = read(game/"pictures.json")
    detail, = read(game/"gga_run_details.json")["per_game_results"]
    score_row, = pl.read_parquet(game/"submission.parquet").to_dicts()
    assert practice["gateway_row"] == score_row and detail["normalized_score"] == score_row["score"]
    assert practice["raw_score"] == detail["score"] and practice["seed"] == detail["seed"]
    seconds = 30 if case in NUMBER_CASES else 45
    assert practice["game_s"] == seconds and practice["practice_date"] == DATE
    assert practice["notebook_sha256"] == notebook and practice["steps"] == len(raw) == len(pictures)
    assert pictures[0]["info"]["controls"] == (SENTENCES if wording=="sentences" else CASES)[case]
    frames = [r["frame"] for r in raw]
    assert frames == sorted(set(frames))
    missing = sorted(set(range(4,seconds * 20,4)) - set(frames))
    counts = Counter(r["key"] for r in raw if r["tool"] == "press_key")
    terms = Counter(r["tool"] for r in raw)
    assert all(k in ("press_key", "skip") for k in terms), terms
    known = {}
    for entry, r in zip(pictures, raw, strict=True):
        digest = r["image_sha256"]
        assert (entry["image"],entry["frame"]) == (digest,r["frame"])
        if digest not in known:
            path = game / "pictures" / (digest + ".jpg")
            assert sha256(path.read_bytes()).hexdigest() == digest and path.stat().st_size == r["image_bytes"]
            known[digest] = path
    timeline = [{"frame":r["frame"], "seconds":r["seconds"], "picture":r["image_sha256"], "key":r["key"]}
                for r in raw]
    first = next((r for r in timeline if r["key"]), None)
    confirmed = [a["frame"] for a,b in zip(raw,raw[1:]) if a["tool"]=="press_key" and
                 a["frame"]+4 == b["frame"] and check["confirmed"](b["previous"],"press_key",b["frame"])]
    result = dict(controls=pictures[0]["info"]["controls"], notebook=notebook, seed=practice["seed"], seconds=seconds, replies=len(raw), missing=missing,
                  opening=timeline[0]["picture"], first_control=first, keys=dict(counts), tools=dict(terms),
                  confirmed_keys=len(confirmed), errors={k:practice[k] for k in ("refused","agent_errors","dropped")},
                  gateway_row=score_row)
    if case in NUMBER_CASES:
        rows = check["read_pictures"](game, game/"notebook")
        for row in rows:
            if row["key"]:
                row["key"] = "Arrow" + KEYS[case][row["key"]]
        result["moves"] = check["summarize"](rows,seconds=seconds)
        score = run_path(str(BENCH / "animated-number-merge/score.py"))
        models = score["templates"]()
        scores = {}
        for key, path in known.items():
            with Image.open(path) as image:
                scores[key] = score["panel_readings"](image.crop((0,86,840,145)).convert("RGB"), models)
        for r, row in zip(timeline, rows, strict=True):
            r["counters"], r["board"] = scores[r["picture"]], row["board"]
        agreeing = [(r["frame"],a) for r in timeline for a,b in [r["counters"]] if a is not None and a==b]
        result["highest_agreeing_counters"] = max(agreeing, key=lambda v:v[1]) if agreeing else None
    else:
        crates = run_path(str(BENCH / "crate-pushing/score.py"))
        boxes = {}
        for key, path in known.items():
            try:
                view = crates["photograph"](path,key)
            except ValueError:
                boxes[key] = None
                continue
            boxes[key] = {"won":True} if view.get("won") else dict(
                player=view["player"], parked=len(view["green"]), unparked=len(view["gold"]))
        for r in timeline:
            r["board"] = boxes[r["picture"]]
        win = next((a for a,b in zip(timeline,timeline[1:]) if a["frame"]+4 == b["frame"] and
                    a["board"] == b["board"] == {"won":True}),None)
        result["win"] = {k:win[k] for k in ("frame","seconds","picture")} if win else None
        result["max_pictured_parked"] = max((r["board"]["parked"] for r in timeline
                                             if r["board"] and "parked" in r["board"]),default=None)
    (out/"first.jpg").write_bytes(known[timeline[0]["picture"]].read_bytes())
    (out/"last.jpg").write_bytes(known[timeline[-1]["picture"]].read_bytes())
    put(out/"timeline.json", timeline)
    put(out/"result.json", result)
    return result


if __name__ == "__main__":
    game, out, case, notebook, kit, wording = sys.argv[1:]
    print(measure(Path(game),Path(out),case,notebook,Path(kit),wording))
