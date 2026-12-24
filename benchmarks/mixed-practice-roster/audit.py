"""Reconcile both complete sessions with the camera, applied inputs and native organizer files."""
from argparse import ArgumentParser
from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory
from zlib import crc32

import pyarrow as pa
import pyarrow.parquet as pq

from stage_roster import HERE, BENCH, ANONYMOUS, CRATES, COLUMNS, MEMORY, read

ORDER = ["memory_hard","off_line","memory_easy","blarglike","columns","cavebots","asteroid_capitalist","warehouse"]
RELEASES = read(HERE/"releases.json")
COLUMNS_JUDGE = run_path(str(COLUMNS/"review.py"))["review"]
CRATE_JUDGE = run_path(str(CRATES.parent/"score.py"))["audit"]
sys.path.insert(0,str(MEMORY/"printed-buttons/first-turn/pad-surfaces"))
from compare import labels, registered_case

def save(path, data):
    path.write_text(json.dumps(data,indent=2)+"\n")


@contextmanager
def view(root, game, native, saved):
    """Present one original episode to the existing independent single-game scorers."""
    with TemporaryDirectory() as temp:
        dest = Path(temp)
        folder = root/"games"/game
        for name in ("practice.json","turns.jsonl","pictures","pictures.json"):
            (dest/name).symlink_to((folder/name).resolve())
        (dest/"notebook").symlink_to((root/"notebook").resolve())
        save(dest/"gga_run_details.json", {"per_game_results":[native]})
        pq.write_table(pa.Table.from_pylist([saved]),dest/"submission.parquet")
        yield dest


def outcome(root, game, role, native, saved):
    if game not in ANONYMOUS:
        score = read(root/"games"/game/"practice.json")["practice_score"]
        if score["picture"]:
            photo = score["picture"]
            assert sha256((root/"games"/game/photo["image"]).read_bytes()).hexdigest()==photo["sha256"]
        return dict(kind="public",reading=score)
    with view(root,game,native,saved) as folder:
        if game=="columns":
            data = COLUMNS_JUDGE(folder,"transfer")
            proved = (data["outcome"]=="player win" and data["confirmed_clicks"]==data["player_drops"]
                      and len(data["winning_cells"] or [])==4 and not data["unresolved"])
            return dict(kind="columns",won=proved,details=data)
        if game=="warehouse":
            transcript = read(HERE/"ubuntu-win-text.json")
            confirmed = set()

            def confirm_win_text(key):
                if key != transcript["picture_sha256"] or "A Winner is You!" not in transcript["text"].splitlines():
                    return False
                confirmed.add(key)
                return True

            data = CRATE_JUDGE(folder,seconds=30,confirm_win_text=confirm_win_text)
            if confirmed:
                assert data["win"] and confirmed == {data["win"]["after"]}
            method = "full-frame transcription and English OCR" if confirmed else "original glyph template"
            return dict(kind="warehouse",won=bool(data["win"]),terminal_reader=method,details=data)
        mode=game.removeprefix("memory_")
        titles=(labels() | read(MEMORY.parents[1]/"four-sampled-colors/headings.json") |
                read(MEMORY.parents[1]/"visible-click-response/headings.json"))
        data=registered_case(folder,mode,role,titles,RELEASES)
        return dict(kind="memory",rounds=data["completed"],details=data)


def examine(root, role):
    base=root/role
    practice=read(base/"practice.json")
    native=read(base/"gga_run_details.json")["per_game_results"]
    cameras=read(base/"episode-camera.json")
    parquet=pq.read_table(base/"submission.parquet").to_pylist()
    listener=read(base/"notebook/listening.json")
    server=(base/"notebook/server.log").read_text()
    loads=server.count("[GGA InferenceServer] Loaded agent:")
    assert loads==1 and listener["pid"]>0
    assert listener["notebook_sha256"]==practice["notebook_sha256"]==RELEASES[role]["notebook"]
    assert practice["source_sha256"]==RELEASES[role]["agent"]
    assert practice["practice_date"]=="2028-06-18" and practice["practice_seed_salt"]=="eight-game-handoff"
    assert practice["game_order"]==[r["game_id"] for r in native]==[r["game"] for r in cameras]==ORDER
    assert [r["game_id"] for r in parquet]==ORDER
    episodes={}
    streams={}
    for entry,collector,game,saved in zip(practice["episodes"],cameras,native,parquet,strict=True):
        name=game["game_id"]
        directory=base/"games"/name
        assert entry==read(directory/"practice.json")
        assert entry["game"]==name and entry["notebook_sha256"]==practice["notebook_sha256"]
        assert game["seed"]==entry["seed"]==crc32(("eight-game-handoff:"+name).encode())
        assert saved==entry["gateway_row"] and saved["score"]==game["normalized_score"]
        turns=[json.loads(line) for line in (directory/"turns.jsonl").read_bytes().splitlines()]
        packets=read(directory/"pictures.json")
        ticks=[t["frame"] for t in turns]
        assert ticks==[p["frame"] for p in packets]
        assert collector["checked"]==len(packets)==entry["steps"]==game["steps"]
        assert collector["published"]==(name not in ANONYMOUS)
        info=packets[0]["info"]
        present={"game_id","title","genre"} & info.keys()
        assert present==({"game_id","title","genre"} if collector["published"] else set())
        assert collector["first_frame"]==ticks[0] and collector["last_frame"]==ticks[-1]
        assert collector["first_action"]==turns[0]["previous"]=={}
        frames={}; decision={}; replies={}
        for t,p in zip(turns,packets,strict=True):
            assert t["image_sha256"]==p["image"]==p["recent"][-1][1]
            decision[t["frame"]]=p["image"]
            replies[t["frame"]]=(t["tool"],t["params"])
            for stamp,key in p["recent"]:
                frame=round(20*stamp)
                assert frame not in frames
                frames[frame]=key
        for key in set(frames.values()):
            assert sha256((directory/"pictures"/(key+".jpg")).read_bytes()).hexdigest()==key
        cadence = {k:game["cadence_stats"][k] for k in ("dropped","refused","replaced","relaunches","reloads")}
        rendering = {k:game["render_stats"][k] for k in ("input_timeouts","hangs","relaunch_reasons","reader_lost",
                                                            "observer_failures","wall_capped_s")}
        errors = {k:entry[k] for k in ("agent_errors","dropped","refused")}
        clean = (ticks==list(range(4,600,4)) and list(frames)==list(range(1,597)) and game["status"]=="ok"
                 and game["elapsed_s"]==entry["game_s"]==30 and entry["wall_capped_s"] is None
                 and game["picture_stats"]["drawn"]==600 and not game["action_errors"]
                 and not any(errors.values()) and not any(cadence.values()) and not any(rendering.values()))
        row=dict(seed=game["seed"],seconds=game["elapsed_s"],decisions=len(ticks),frames=len(frames),
                 clean=clean,first=ticks[0],last=ticks[-1],first_camera=next(iter(frames.values())),
                 identifying_fields=sorted(present),organizer_score=game["score"],parquet_score=saved["score"],
                 missing_decisions=sorted(set(range(4,600,4))-set(ticks)),missing_frames=sorted(set(range(1,597))-frames.keys()),
                 cadence=cadence,rendering=rendering,participant_errors=errors,action_errors=game["action_errors"])
        row["result"]=outcome(base,name,role,game,saved) if clean else dict(kind="incomplete")
        episodes[name]=row
        streams[name]=(frames,decision,replies)
    return dict(notebook=practice["notebook_sha256"],participant_loads=loads,server_pid=listener["pid"],
                order=ORDER,episodes=episodes),streams


def measure(root):
    selected,left=examine(root,"selected")
    trial,right=examine(root,"trial")
    comparison={}
    for name in ORDER:
        a,b=(r["episodes"][name] for r in (selected,trial))
        assert a["seed"]==b["seed"]
        row=dict(same_opening=a["first_camera"]==b["first_camera"])
        for key,before,after in zip(("all_pictures","decision_pictures","actions"),left[name],right[name],strict=True):
            common=before.keys() & after.keys()
            row[key]=dict(shared=len(common),matching=sum(before[t]==after[t] for t in common))
        if name not in ANONYMOUS and a["clean"] and b["clean"]:
            def value(r):
                s=r["result"]["reading"]
                return (s["value"],s["unit"],s["evidence"],s["lower_bound"])
            row["same_reading"]=value(a)==value(b)
        comparison[name]=row
    report = dict(selected=selected,trial=trial,comparison=comparison)
    if (root/"saves").exists():
        sdk = read(BENCH/"submission-output/public-roster/hosted-linux/inputs.json")
        server_path, = (name for name in sdk["files"] if name.endswith("/gga_inference_server.py"))
        stages = {}
        for role,identity in RELEASES.items():
            stage = read(root/(role+"-stage.json"))
            assert stage == dict(notebook=identity["notebook"], source=identity["source"], agent=identity["agent"],
                                 sdk_commit=sdk["commit"], verified_files=len(sdk["files"]),
                                 game_assets=sum(name.startswith("assets/") for name in sdk["files"]))
            stages[role] = stage
        report["package_staging"] = stages
        saves = {}
        pins = read(BENCH/"four-color-memory/visible-click-response/package.json")
        for layout,mount in (("nested","competitions/generalist-gaming-agent"),("flat","generalist-gaming-agent")):
            case = root/"saves"/layout
            entry = read(case/"entry.json")
            assert entry["agent_sha256"] == RELEASES["trial"]["agent"]
            assert entry["notebook_sha256"] == RELEASES["trial"]["notebook"]
            assert entry["cells"] == 27 and sorted(entry["compiled_helpers"]) == sorted(pins["native_helpers"])
            assert entry["sdk_path"] == "/kaggle/input/" + mount + "/" + server_path
            rows = pq.read_table(case/"submission.parquet").to_pylist()
            assert rows == [{"game_id":"placeholder","score":0.0}]
            saves[layout] = dict(entry=entry,rows=rows)
        report["offline_saves"] = saves
    return report


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("records",type=Path)
    parser.add_argument("--output",type=Path)
    parser.add_argument("--check",type=Path)
    args=parser.parse_args()
    measured=measure(args.records)
    if args.output: save(args.output,measured)
    if args.check: assert json.loads(json.dumps(measured))==read(args.check)
    for name in ORDER:
        def short(role):
            row=measured[role]["episodes"][name]["result"]
            return row.get("rounds",row.get("won",row.get("reading",{}).get("value")))
        print(name,short("selected"),short("trial"))
