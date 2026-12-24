"""Measure physical camera allocation and prove that the new run survives pruning its reference."""
from argparse import ArgumentParser
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import shutil
from tempfile import TemporaryDirectory

from stage_roster import BENCH, read

Recorder = run_path(str(BENCH / "unfamiliar-paddle/play.py"))["PictureRecorder"]


def verify(original, recorded):
    manifest = (original / "pictures.json").read_bytes()
    assert manifest == (recorded / "pictures.json").read_bytes()
    keys = {key for p in json.loads(manifest) for _, key in p["recent"]}
    photos = {p.stem for p in (recorded / "pictures").glob("*.jpg")}
    assert keys == photos == {p.stem for p in (original / "pictures").glob("*.jpg")}
    for key in keys:
        name = key + ".jpg"
        data = (recorded / "pictures" / name).read_bytes()
        assert sha256(data).hexdigest() == key and data == (original / "pictures" / name).read_bytes()
    return sha256(manifest).hexdigest()


def reproduce(source, output, reference=None):
    output.mkdir(parents=True)
    recorder = Recorder(output, reference=reference)

    @lru_cache(maxsize=64)
    def camera(key):
        return (source / "pictures" / (key + ".jpg")).read_bytes()

    for item in read(source / "pictures.json"):
        recorder.observe(dict(frame=item["frame"], elapsed_s=item["seconds"], image=camera(item["image"]),
                              frames=[(t,camera(k)) for t,k in item["recent"]], held=item["held"], info=item["info"]))
    recorder.finish()
    return verify(source, output)


def inventory(folder):
    files = {}
    for path in (folder / "pictures").glob("*.jpg"):
        st = path.stat()
        files[path.name] = ((st.st_dev, st.st_ino), st.st_size, st.st_blocks * 512)
    return files


def allocation(*inventories):
    unique = {identity: allocated for group in inventories for identity,_,allocated in group.values()}
    return sum(unique.values())


def compare(records, work):
    games = sorted((records / "selected/games").iterdir())
    assert len(games) == 8
    rows = {}
    for source in games:
        game = source.name
        trial = records / "trial/games" / game
        original, ordinary, linked = (work / role / game for role in ("selected","ordinary","linked"))
        first_hash = reproduce(source, original)
        second_hash = reproduce(trial, ordinary)
        assert reproduce(trial, linked, original/"pictures") == second_hash
        left, right, after = map(inventory, (original,ordinary,linked))
        overlap = left.keys() & right.keys()
        shared = [key for key in after if key in left and after[key][0] == left[key][0]]
        assert set(shared) == overlap and all(left[k][0] != right[k][0] for k in overlap)
        stats = read(linked / "camera-storage.json")
        assert stats == dict(unique_files=len(right), shared_files=len(shared),
                             shared_bytes=sum(after[k][1] for k in shared))
        rows[game] = dict(selected_manifest=first_hash, trial_manifest=second_hash, selected_files=len(left),
                          trial_files=len(right), shared_files=len(shared), shared_jpeg_bytes=stats["shared_bytes"],
                          ordinary_allocated=allocation(left,right), linked_allocated=allocation(left,after))
    shutil.rmtree(work / "selected")
    for game,row in rows.items():
        assert verify(records / "trial/games" / game, work / "linked" / game) == row["trial_manifest"]
    totals = {k:sum(r[k] for r in rows.values()) for k in ("selected_files","trial_files","shared_files",
              "shared_jpeg_bytes","ordinary_allocated","linked_allocated")}
    saved = totals["ordinary_allocated"] - totals["linked_allocated"]
    return dict(games=rows, totals=totals, allocated_bytes_saved=saved,
                fraction_saved=saved/totals["ordinary_allocated"], restored_after_reference_removal=True)


def live(run, reference, *, check_inodes=True):
    practice = read(run/"practice.json")
    native = read(run/"gga_run_details.json")["per_game_results"][0]
    packets = read(run/"pictures.json")
    turns = [json.loads(line) for line in (run/"turns.jsonl").read_bytes().splitlines()]
    assert native["game_id"] == "off_line" and native["seed"] == read(reference/"practice.json")["seed"]
    assert native["status"] == "ok" and not native["action_errors"] and practice["wall_capped_s"] is None
    assert all(not practice[k] for k in ("agent_errors","dropped","refused"))
    assert all(not native["cadence_stats"][k] for k in ("dropped","refused","replaced","relaunches","reloads"))
    assert all(not native["render_stats"][k] for k in ("input_timeouts","hangs","relaunch_reasons","reader_lost","observer_failures","wall_capped_s"))
    assert [p["frame"] for p in packets] == [p["frame"] for p in turns] == list(range(4,600,4))
    assert all(t["image_sha256"] == p["image"] == p["recent"][-1][1] for p,t in zip(packets,turns))
    assert [round(t*20) for p in packets for t,_ in p["recent"]] == list(range(1,597))
    assert native["elapsed_s"] == 30 and native["picture_stats"]["drawn"] == 600
    manifest = verify(run,run)
    actual, previous = inventory(run), inventory(reference)
    shared = actual.keys() & previous.keys()
    assert shared
    if check_inodes:
        assert all(actual[k][0] == previous[k][0] for k in shared)
    else:
        # Independent downloads cannot preserve hard links across distinct archives.
        assert all((run/"pictures"/k).read_bytes() == (reference/"pictures"/k).read_bytes() for k in shared)
    stats = read(run/"camera-storage.json")
    assert stats == dict(unique_files=len(actual), shared_files=len(shared), shared_bytes=sum(actual[k][1] for k in shared))
    return dict(seed=native["seed"], decisions=len(turns), frames=596, manifest=manifest, **stats)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("records",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("--scratch",type=Path)
    parser.add_argument("--live-race",type=Path)
    args = parser.parse_args()
    if args.live_race:
        result = live(args.live_race,args.records/"selected/games/off_line")
    else:
        with TemporaryDirectory(dir=args.scratch) as temp:
            result = compare(args.records,Path(temp))
    args.output.write_text(json.dumps(result,indent=2)+"\n")
    print(result.get("totals",result))
