"""Verify the opening, input acknowledgments and finished game from the actual photographs."""
from argparse import ArgumentParser
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import sys
import pyarrow.parquet as pq
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from score import audit, near_point, photograph


def read(path):
    return json.loads(path.read_bytes())


def frames(folder):
    camera = read(folder/"pictures.json")
    times = {round(t*20): key for packet in camera for t,key in packet["recent"]}
    history = [json.loads(line) for line in (folder/"camera-requests.jsonl").read_bytes().splitlines()]
    for packet, context in zip(camera, history, strict=True):
        assert packet["frame"] == context["frame"]
        for t, key in context["history"]:
            assert times.setdefault(round(t*20), key) == key
    turns = [json.loads(line) for line in (folder/"turns.jsonl").read_bytes().splitlines()]
    assert [p["frame"] for p in camera] == [t["frame"] for t in turns]
    assert all(t["image_sha256"] == times[t["frame"]] for t in turns)
    assert not {"genre","title","game_id"} & camera[0]["info"].keys()
    return times, turns


def same_points(a, b):
    return len(a) == len(b) and all(any(near_point(pt, other) for other in b) for pt in a)


def inspect(folder, model, seconds, *, build_record=HERE/"builds.json"):
    times, turns = frames(folder)
    first = times[1]
    logs = read(folder/"practice.json")
    (official,) = read(folder/"gga_run_details.json")["per_game_results"]
    (row,) = pq.read_table(folder/"submission.parquet").to_pylist()
    assert row == logs["gateway_row"]
    assert official["status"] == "ok" and not official["action_errors"]
    assert not any(official["cadence_stats"][k] for k in ("relaunches","replaced","refused","dropped","reloads"))
    assert official["steps"] == logs["steps"] == len(turns)
    assert logs["notebook_sha256"] == read(folder/"notebook/listening.json")["notebook_sha256"]
    pins = read(build_record)
    role = folder.name.split("-")[-1]
    if role != "walk":
        assert logs["notebook_sha256"] == pins["trial" if role=="missing" else role]["notebook"]
    transcripts = {}

    def confirm(key):
        from tesserocr import PSM, PyTessBaseAPI
        assert sha256((model/"eng.traineddata").read_bytes()).hexdigest() == "7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2"
        with Image.open(folder/"pictures"/(key+".jpg")) as im, PyTessBaseAPI(path=str(model),lang="eng",psm=PSM.SPARSE_TEXT) as api:
            api.SetImage(im)
            transcripts[key] = api.GetUTF8Text()
        return "A Winner is You!" in transcripts[key].splitlines()

    @lru_cache(maxsize=256)
    def picture(key):
        return photograph(folder/"pictures"/(key+".jpg"),key,confirm_win_text=confirm)

    opening = picture(first)
    moving = [t for t in turns if t["tool"] != "skip"]
    assert all(t["tool"] == "press_key" for t in moving)
    missing = sorted(set(range(4, seconds*20,4)) - {t["frame"] for t in turns})
    missing_pictures = sorted(set(range(1,seconds*20-3)) - times.keys())
    result = dict(decisions=len(turns), pictures=len(times), missing_decisions=missing, missing_pictures=missing_pictures,
                  seed=official["seed"], opening=first, opening_player=list(opening["player"]), crates=len(opening["gold"]+opening["green"]),
                  visible_targets=len(opening["green"]+opening["goals"]), arrows=len(moving), notebook=logs["notebook_sha256"],
                  win=None)
    if not missing and not missing_pictures:
        full = audit(folder,seconds=seconds,confirm_win_text=confirm)
        result.update(win=full["win"], controls=full["controls_with_following_picture"])
    if moving:
        first_move = moving[0]
        source = picture(times[first_move["frame"]])
        receipt = next(t["previous"] for t in turns if t["frame"] > first_move["frame"])
        assert receipt["tool"] == "press_key" and receipt["ok"] and not any(
            receipt.get(k) for k in ("error","dropped","replaced","notice"))
        assert first_move["frame"] < receipt["run_frame"] <= receipt["received_frame"]
        for tick, key in sorted(times.items()):
            if tick < receipt["run_frame"] or key == first:
                continue
            after = picture(key)
            if not near_point(source["player"],after["player"]):
                assert same_points(source["gold"]+source["green"],after["gold"]+after["green"])
                result["first_walk"] = dict(request=first_move["frame"], key=first_move["key"], applied=receipt["run_frame"],
                                            pictured=tick, after=key, source=list(source["player"]), destination=list(after["player"]),
                                            exposed_target=any(near_point(source["player"], pt) for pt in after["goals"]),
                                            target_centers_after=[list(point) for point in after["goals"]])
                break
    result["finish_transcription"] = transcripts
    return result


def measure(root, model):
    data = {}
    fixtures = read(root/"fixtures.json")
    for path in sorted(root.iterdir()):
        if path.is_dir() and (path/"turns.jsonl").exists():
            d = read(path/"practice.json")
            assert d["game_s"] == int(d["game_s"])
            data[path.name] = inspect(path, model, int(d["game_s"]))
    normal_path = fixtures["13"]["keys"]
    original_frames, original_turns = frames(root/"13-walk")
    assert [t["key"] for t in original_turns if t["tool"]=="press_key"] == normal_path
    reference = data["13-parent"]["opening"]
    matched = [t for t,key in original_frames.items() if key == reference]
    assert matched and data["13-trial"]["opening"] == reference
    pairs = {}
    for layout in fixtures:
        parent = "parent" if layout == "13" else "selected"
        prior, new = (data[f"{layout}-{role}"] for role in (parent, "trial"))
        assert prior["opening"] == new["opening"] and prior["seed"] == new["seed"]
        assert new["crates"] == new["visible_targets"]+1
        pairs[layout] = dict(baseline=parent, baseline_arrows=prior["arrows"], baseline_win=prior["win"],
                             first_walk=new.get("first_walk"), trial_win=new["win"], trial_arrows=new["arrows"])
    missing = data["13-missing"]
    assert missing["arrows"] == 1 and missing["first_walk"]["exposed_target"] is False and missing["win"] is None
    return dict(games=data, pairs=pairs, ordinary_walk=dict(keys=normal_path, matched_first_frame=min(matched),
                       matched_opening=reference, matching_frames=len(matched)))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("records","model","output"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    result = measure(args.records, args.model.resolve())
    args.output.write_text(json.dumps(result,indent=2)+"\n")
    for layout,row in result["pairs"].items():
        print(layout,row["baseline_arrows"],row["first_walk"],row["trial_win"],flush=True)
