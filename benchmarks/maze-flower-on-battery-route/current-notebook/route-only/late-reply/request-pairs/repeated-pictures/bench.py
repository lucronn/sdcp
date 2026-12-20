"""Pair the old and staged practice readers on 149 real, ordered maze observations."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys
from time import thread_time_ns
from unittest.mock import patch


def digest(value):
    return sha256(json.dumps(value,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def corpus(folder):
    path = folder / "navigator.jsonl"
    assert sha256(path.read_bytes()).hexdigest() == "fff6d006480081298d0bf4e82d9cd142f8b1cdc6b960482e48acb812e22171a6"
    rows = []
    for line in path.read_bytes().splitlines():
        item = json.loads(line)
        # Separate reads also exercise equal bytes held by different Python objects.
        jpeg = (folder / "pictures" / (item["image"]+".jpg")).read_bytes()
        assert sha256(jpeg).hexdigest() == item["image"]
        rows.append((item,jpeg))
    assert len(rows)==149
    return rows


def controls(reader_class):
    counter = []
    a, b, bad = (b"\xff\xd8" + v for v in (b"A", b"B", b"bad"))
    def read(image):
        counter.append(len(image))
        if image == bad: raise ValueError("unreadable")
        return {"score":5}
    with patch("dungeon_movement.pictured_hud",read):
        reader = reader_class()
        reader.read(a)
        reader.read(bytes(bytearray(a)))
        assert counter == [len(a)]
        reader.read(b)
        reader.read(a)
        mutable = bytearray(a)
        reader.read(mutable)
        mutable[-1]=66
        reader.read(mutable)
        reader.read(b"png")
        reader.read(b"png")
        large = b"\xff\xd8" + bytes(4*1024*1024)
        reader.read(large)
        reader.read(large)
        reader.read(a)
        try:
            reader.read(bad)
        except ValueError:
            pass
        else:
            raise AssertionError("Missing decode failure")
        reader.read(a)
        assert counter == [3,3,3,3,3,3,3,len(large),len(large),3,5,3]
    return len(counter)


def main(project, source, dest, host):
    sys.path.insert(0,str(project))
    from agent import DungeonReadings, dungeon_scene
    from dungeon_movement import pictured_hud
    if host == "linux":
        from maze_terrain_witness import WitnessReadings
        scene_readings = WitnessReadings
    else:
        scene_readings = DungeonReadings
    from importlib.util import module_from_spec, spec_from_file_location

    here=Path(__file__).resolve().parent
    spec=spec_from_file_location("staged_maze_reader",here/"practice_maze_picture.py")
    reader_module=module_from_spec(spec)
    spec.loader.exec_module(reader_module)
    reader_class=reader_module.MazePictureReader
    rows=corpus(source)
    hits=sum(a[0]["image"]==b[0]["image"] for a,b in zip(rows,rows[1:]))
    def run(use_reader, motion, verify):
        readings=scene_readings() if motion else None
        reader=reader_class(readings) if use_reader else None
        results=[]
        total=0
        for row,jpeg in rows:
            start=thread_time_ns()
            if reader is None:
                hud=pictured_hud(jpeg)
                if motion:
                    readings.terrain_view = None
                scene=dungeon_scene(jpeg,readings) if motion else None
            else:
                hud,scene=reader.read(jpeg)
            total+=thread_time_ns()-start
            if not motion:
                if verify: results.append([row["frame"],hud])
                continue
            cells,scene_hud=scene
            view=readings.terrain_view
            resolved=readings.terrain.resolve(view,cells,scene_hud,row["frame"],row["info"]["grid_frames"],row["last_action"])
            if verify:
                result=[row["frame"],hud,scene_hud,"".join(cells),"".join(resolved),readings.terrain.changes]
                if view:
                    size,board=view
                    result.extend([size,board.size,board.mode,sha256(board.tobytes()).hexdigest()])
                results.append(result)
        return total,results

    checks={}
    for motion in (False,True):
        _,old=run(False,motion,True)
        _,new=run(True,motion,True)
        assert old==new and len(old)==len(rows)
        checks["motion" if motion else "hud_only"]=digest(old)
    negative=controls(reader_class)
    pairs=[]
    for i in range(7):
        times={}
        for name in (("old","trial") if i%2==0 else ("trial","old")):
            times[name],_=run(name=="trial",True,False)
        pairs.append(times)
    medians={key:median(p[key] for p in pairs) for key in ("old","trial")}
    result=dict(host=host,frames=len(rows),distinct=len({v["image"] for v,_ in rows}),adjacent=hits,
        eligibility_decodes=negative,readings=checks,reader_sha256=sha256((here/"practice_maze_picture.py").read_bytes()).hexdigest(),
        pairs_ns=pairs,median_cpu_ns=medians,cpu_reduction_pct=round(100*(1-medians["trial"]/medians["old"]),3),
        pass_threshold=medians["trial"]<=.92*medians["old"])
    (dest/"reader.json").write_text(json.dumps(result,indent=2)+"\n")
    print(host, result["cpu_reduction_pct"], result["pass_threshold"],flush=True)


if __name__=="__main__":
    main(*(Path(p).resolve() for p in sys.argv[1:4]),sys.argv[4])
