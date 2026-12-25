"""Re-score original game clocks and verify the pixels for the registered crop comparison."""
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
from statistics import median
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
RUN = run_path(str(HERE.parents[1] / "run.py"))
SUMMARY = run_path(str(HERE.parents[1] / "rematches.py"))["summarize"]
read = RUN["games"].read
ROLES = ("previous", "trial")
MODES = ("serif", "repeat-a", "repeat-b", "repeat-c", "serif-duplicate")


def audit_game(archives, mode, kit):
    case = "serif" if mode.startswith("repeat-") else mode
    machine = read(archives / (mode + "-machine.json"))
    reverse = mode in {"repeat-a", "repeat-c", "serif-duplicate"}
    assert machine["mode"] == mode and machine["order"] == list(ROLES[::-1] if reverse else ROLES)
    path = archives / (mode + ".tar.gz")
    with TemporaryDirectory() as temp:
        root = Path(temp)
        with tarfile.open(path) as bundle:
            bundle.extractall(root, filter="data")
        output = root / "score.json"
        RUN["games"].score(root, output, only=case, fixtures=RUN["contest_check"].CASES,
                           builds=RUN["builds"](HERE), headings=read(RUN["OPTICS"] / "headings.json"), kit=kit)
        scores = read(output)
        assert scores == read(archives / (mode + "-games.json"))
        previous, trial = (scores[case][role] for role in ROLES)
        assert previous["seed"] == trial["seed"] and previous["opening"] == trial["opening"]
        row = dict(mode=mode, host=machine, seed=trial["seed"], opening=trial["opening"],
                   archive=sha256(path.read_bytes()).hexdigest())
        for role in ROLES:
            folder = root / case / role
            for photo in (folder / "pictures").glob("*.jpg"):
                assert sha256(photo.read_bytes()).hexdigest() == photo.stem
            score = scores[case][role]
            row[role] = dict(**SUMMARY(score, folder), clicks=score["clicks"], decisions=score["decisions"])
    return row


def audit_readings(host):
    measured = read(HERE / (host + "-readings.json"))
    before, after = (measured["panels"][r] for r in ROLES)
    assert len(before) == len(after) == 25
    for old, new in zip(before, after, strict=True):
        assert old["camera"] == new["camera"] and old["point"] == new["point"]
        assert old["crops"] == new["crops"] and old["full_loads"] == 1 and new["full_loads"] == 0
        (call,) = new["native_calls"]
        assert call["used"] and len(call["boxes"]) == len(new["crops"])
    opening = after[0]
    pixels = dict(previous=opening["size"][0] * opening["size"][1],
                  trial=sum(c["size"][0]*c["size"][1] for c in opening["crops"]))
    timings = measured["crop_pairs"]
    assert pixels == measured["pixels"] and len(timings) == 40
    crop = {r: median(t[r] for t in timings) for r in ROLES}
    starts = measured["opening_pairs"]
    assert len(starts) == 8 and all(t[r]["point"] == opening["point"] for t in starts for r in ROLES)
    decision = {r: median(t[r]["ms"] for t in starts) for r in ROLES}
    assert crop == measured["crop_ms"] and decision == measured["opening_ms"]
    return dict(cameras=len(after), crops=sum(len(v["crops"]) for v in after),
                returned_pixels=pixels, output_reduction=1-pixels["trial"]/pixels["previous"],
                crop_ms=crop, crop_reduction=1-crop["trial"]/crop["previous"], decision_ms=decision,
                faster_crop_pairs=sum(t["trial"] < t["previous"] for t in timings),
                faster_decision_pairs=sum(t["trial"]["ms"] < t["previous"]["ms"] for t in starts))


def audit(archives, kit):
    rows = [audit_game(archives, mode, kit) for mode in MODES]
    unique = rows[:-1]
    assert len({(r["seed"], r["opening"]) for r in unique}) == 1
    counts = {r: sum(p[r]["complete_game"] for p in unique) for r in ROLES}
    readings = {host: audit_readings(host) for host in ("mac", "ubuntu")}
    exact_point = all(p["previous"]["first_control"] == p["trial"]["first_control"] == "click"
                      and p["previous"]["first_point"] == p["trial"]["first_point"] for p in unique)
    duplicate = all(rows[-1][r]["clicks"] == 0 for r in ROLES)
    return dict(readings=readings, pairs=rows, complete_games=counts,
                six_round_games={r: sum(p[r]["rounds"] == 6 for p in unique) for r in ROLES},
                median_first_ms={r: median(p[r]["first_ms"] for p in unique) for r in ROLES},
                faster_game_pairs=sum(p["trial"]["first_ms"] < p["previous"]["first_ms"] for p in unique),
                same_opening_click=exact_point, duplicate_withheld=duplicate,
                region_target=all(r["output_reduction"] >= .9 for r in readings.values())
                    and readings["ubuntu"]["crop_reduction"] >= .30,
                cadence_target=counts["trial"] >= 3 and counts["trial"] > counts["previous"]
                    and exact_point and duplicate)


if __name__ == "__main__":
    archives, kit, output = (Path(arg).resolve() for arg in sys.argv[1:])
    output.write_text(json.dumps(audit(archives, kit), indent=2) + "\n")
