"""Recount individual lives and title holds from the organizer's JPEGs and input receipts."""
from itertools import groupby
import json
from pathlib import Path
import sys

from native import BENCH, CASES, HERE, STUDY, load
sys.path[:0] = [str(HERE.parents[1]), str(STUDY), str(BENCH / "unfamiliar-paddle")]
from audit import frames, split, templates
from camera_replay import camera_turns
from counter import digit, identify, title_ink
from ubuntu_scores import references


def runs(values):
    return [(flag, list(group)) for flag, group in groupby(values, key=values.get)]


def score(folder, refs, serialize, seconds):
    record = load(folder / "practice.json")
    turns = {t["frame"]: t for t, *_ in camera_turns(folder, record["steps"], serialize)}
    pics = frames(folder)
    last = seconds * 20 - 4
    if (sorted(pics) != list(range(1, last+1)) or sorted(turns) != list(range(4, last+1, 4))
            or any(record[k] for k in ("dropped", "refused", "agent_errors"))):
        raise ValueError(f"Incomplete camera or control data in {folder.name}")
    def jpeg(frame):
        return (folder / "pictures" / (pics[frame] + ".jpg")).read_bytes()
    opening = title_ink(jpeg(1))
    if opening.sum() < 200:
        raise ValueError("Opening reference has insufficient title ink")
    numbers, titles = {}, {}
    for frame in sorted(pics):
        raw = jpeg(frame)
        number = identify(digit(raw), refs)
        is_title = False
        if number is None:
            ink = title_ink(raw)
            is_title = (ink & opening).sum() > .95 * (ink | opening).sum()
        titles[frame] = bool(is_title)
        numbers[frame] = number
    windows = []
    for title, ticks in runs(titles):
        if not title:
            continue
        if len(ticks) < 2:
            raise ValueError(f"Isolated title picture at {folder.name} {ticks[0]}")
        window = dict(start=ticks[0], end=ticks[-1], frames=len(ticks),
                      first_jpeg=pics[ticks[0]], last_jpeg=pics[ticks[-1]])
        starts = []
        for frame in sorted(turns):
            if not ticks[0] <= frame <= ticks[-1]:
                continue
            turn = turns[frame]
            if turn["tool"] == "press_key" and turn["params"] == {"key": "Space"}:
                receipt = turns.get(frame+4, {}).get("previous", {})
                if (receipt.get("ok") and receipt.get("tool") == "press_key"
                        and frame <= receipt.get("run_frame", -1) <= frame+4):
                    starts.append({"frame": frame, "run_frame": receipt["run_frame"]})
        window["accepted_starts"] = starts
        windows.append(window)
    if not windows or windows[0]["start"] != 1:
        raise ValueError("Missing pictured opening")
    lives = []
    for i, window in enumerate(windows):
        start = window["end"] + 1
        end = windows[i+1]["start"]-1 if i+1 < len(windows) else last
        if start > end:
            continue
        changes = []
        current = None
        for tick in range(start, end):
            n = numbers[tick]
            if n is None or n == current or numbers[tick+1] != n:
                continue
            if (current is None and n != 0) or (current is not None and n != current+1):
                raise ValueError(f"Unexplained score change on {folder.name} at {tick}: {current} to {n}")
            changes.append(dict(frame=tick, score=n, jpeg=pics[tick]))
            current = n
        unknown = [k for k in range(start, end+1) if numbers[k] is None]
        gaps = [list(v) for _, v in groupby(enumerate(unknown), key=lambda pair: pair[1]-pair[0])]
        if current is None or any(len(g) >= 20 for g in gaps):
            raise ValueError(f"Unverified play interval in {folder.name}, frames {start}–{end}")
        lives.append(dict(start=start, end=end, peak=current, changes=changes, unreadable=unknown,
                          pictured_counter_frames=end-start+1-len(unknown)))
    record = dict(seed=record["seed"], notebook=record["notebook_sha256"], frames=len(pics),
                  decisions=len(turns), failures={k:record[k] for k in ("dropped","refused","agent_errors")},
                  titles=windows, lives=lives, first_life=lives[0]["peak"] if lives else None,
                  best=max((row["peak"] for row in lives), default=None))
    return record, turns, pics


def mac_check(root, kit, earlier_mac):
    sys.path.insert(0, str(kit))
    from kaggle_evaluation.core.relay import Client
    serialize = Client("127.0.0.1").serialize_request
    refs = templates(earlier_mac)
    pair = []
    for role, study in (("parent", HERE.parent), ("revised", HERE)):
        folder = root / ("june18-" + role)
        p = load(folder / "practice.json")
        if (p["practice_date"],p["practice_seed_salt"],p["notebook_sha256"]) != (
                CASES[0][1],CASES[0][2],load(study / "package.json")["notebook"]):
            raise ValueError("Unexpected Mac game or participant")
        pair.append(score(folder, refs, serialize, 30))
    a,b = pair
    if a[0]["seed"] != b[0]["seed"] or a[2][1] != b[2][1]:
        raise ValueError("Unequal Mac openings")
    return dict(parent=a[0], revised=b[0], first_different_action=split(a,b),
                matching_pictures=sum(a[2][i] == b[2][i] for i in a[2]))


def audit(root, kit, earlier_linux, earlier_mac, prior_june18):
    sys.path.insert(0, str(kit))
    from kaggle_evaluation.core.relay import Client
    serialize = Client("127.0.0.1").serialize_request
    refs = references(earlier_linux, earlier_mac)
    output = {}
    for name, day, salt, _ in CASES:
        pair = []
        for role, study in (("parent", HERE.parent), ("revised", HERE)):
            folder = root / f"{name}-{role}"
            rec = load(folder / "practice.json")
            if (rec["practice_date"], rec["practice_seed_salt"], rec["notebook_sha256"]) != (
                    day, salt, load(study / "package.json")["notebook"]):
                raise ValueError(f"Invalid pairing in {folder.name}")
            pair.append(score(folder, refs, serialize, 30 if name == "june18" else 60))
        a, b = pair
        if a[0]["seed"] != b[0]["seed"] or a[2][1] != b[2][1]:
            raise ValueError(f"Mismatched opening in {name}")
        case = dict(parent=a[0], revised=b[0], first_different_action=split(a,b),
                    matching_pictures=sum(a[2][f] == key for f,key in b[2].items()))
        if name == "june18":
            prior = score(prior_june18, refs, serialize, 30)
            case["original_parent_match"] = dict(
                pictures=sum(a[2][i] == prior[2][i] for i in a[2]),
                actions=sum((t["tool"], t["params"]) == (prior[1][i]["tool"], prior[1][i]["params"])
                            for i,t in a[1].items()))
        output[name] = case
    return output


if __name__ == "__main__":
    if sys.argv[1:2] == ["mac"]:
        result = mac_check(*map(Path, sys.argv[2:]))
    else:
        result = audit(*map(Path, sys.argv[1:]))
    print(json.dumps(result, indent=2))
