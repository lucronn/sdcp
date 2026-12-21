"""Reconcile the pictured result, organizer clock, complete inputs and replay for one game."""
import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

import polars as pl
from play_linux import HERE, IDS, PRIOR, save

sys.path[:0] = [str(PRIOR/"early-turns/full-board"),str(PRIOR)]
from check import confirmed
from pictures import inspect


def load(path):
    return json.loads(path.read_bytes())


def score(root):
    game=root/"game"
    out=root/"analysis"
    out.mkdir(exist_ok=True)
    practice=load(game/"practice.json")
    identity=load(root/"identity.json")
    config=IDS["cases"][identity["case"]]
    original,=load(game/"gga_run_details.json")["per_game_results"]
    parquet,=pl.read_parquet(game/"submission.parquet").to_dicts()
    runtime=game/"notebook"
    assert practice["notebook_sha256"]==identity["notebook"]==IDS["notebook"]
    assert practice["practice_seed_salt"]==config["salt"] and practice["practice_date"]==config["day"]
    assert (practice["seed"],practice["raw_score"],practice["gateway_row"])==(original["seed"],original["score"],parquet)
    assert parquet["score"]==original["normalized_score"]
    if identity["case"]=="comparison":
        assert practice["seed"]==3685263575
    assert (runtime/"agent.py").read_bytes()==(root/"source/agent.py").read_bytes()
    assert len(list(runtime.glob("*.so")))==6
    def report(script,*args):
        data=subprocess.check_output([sys.executable,str(script),*map(str,args)])
        return json.loads(data)
    boards=out/"boards.jsonl.gz"
    moves=report(PRIOR/"check.py","--run",game,"--modules",runtime,"--write-journal",boards)
    save(out/"moves.json",moves)
    pictures=inspect(game,out/"evidence",boards)
    save(out/"pictured.json",pictures)
    replay=report(PRIOR/"benchmark.py",game,root/"kit","--worker",runtime,"--compare-until-change")
    save(out/"exact-replay.json",replay)
    with gzip.open(boards,"rt") as stream:
        rows=list(map(json.loads,stream))
    frames=[r["frame"] for r in rows]
    ack=sum(left["tool"]=="press_key" and right["frame"]==left["frame"]+4 and
            confirmed(right["previous"],left["tool"],right["frame"]) for left,right in zip(rows,rows[1:]))
    first=next((r["board"] for r in rows if r["board"] is not None),None)
    camera=original["picture_stats"]
    cadence=original["cadence_stats"]
    assert len(rows)==practice["steps"]==original["steps"]
    misses=sorted(set(range(4,14400,4))-set(frames))
    assert moves["missing_frames"]==misses
    counters=dict(missing=len(misses),late_replies=cadence["behind"],dropped=cadence["dropped"],
                  refused=cadence["refused"],action_errors=original["action_errors"],
                  participant_errors=practice["agent_errors"],input_timeouts=original["render_stats"]["input_timeouts"])
    complete=(original["status"]=="ok" and original["elapsed_s"]==720 and len(rows)==cadence["replies"]==3599
              and not any(counters.values()) and replay=={"matching_prefix":3599,"first_change":None})
    messages={k:dict(frame=v["frame"],seconds=v["seconds"],image=v["image"],
                     fade_start_s=v["first_fade"]["seconds"] if v["first_fade"] else None)
              for k,v in pictures["first_messages"].items()}
    terminal="win" if "win" in messages else "loss" if "loss" in messages else "unconfirmed"
    for name, row in (("opening",rows[0]),("finish",rows[-1])):
        blob=(game/"pictures"/(row["image_sha256"]+".jpg")).read_bytes()
        assert sha256(blob).hexdigest()==row["image_sha256"]
        (out/(name+".jpg")).write_bytes(blob)
    result=dict(case=identity["case"],notebook=IDS["notebook"],seed=practice["seed"],day=config["day"],salt=config["salt"],
                seconds=original["elapsed_s"],opening=first,opening_picture=rows[0]["image_sha256"],
                finish_picture=rows[-1]["image_sha256"],six_minute_score=pictures["six_minutes"]["score"],
                finish_score=pictures["finish"]["score"],terminal=terminal,messages=messages,
                largest_readable_tile=max((int(v) for v in moves["first_seen_tiles"]),default=None),
                arrows=moves["arrows"],acknowledged_arrows=ack,decisions=len(rows),
                all_action_replay=replay,scheduled=3599,applied=cadence["replies"],delivery=counters,clean=complete,
                camera_frames=pictures["observed_camera_frames"],drawn=camera["drawn"],late_camera_frames=camera["late"],
                organizer_raw=original["score"],organizer_parquet=parquet["score"],browser=practice["rendering"]["browser"])
    save(root/"result.json",result)
    print(json.dumps(result),flush=True)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root",type=Path)
    score(cli.parse_args().root.resolve())
