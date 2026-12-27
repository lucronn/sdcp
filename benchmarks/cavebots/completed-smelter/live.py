"""Independently check the 60-second organizer game and retain its original Q windows."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile

from replay import replay

HERE = Path(__file__).resolve().parent
CASES = {
    "november": ("2026-11-03", "first-known-mine-nov03", 60, "parent"),
    "august": ("2026-08-16", "mine-full-shift-aug16", 450, "notebook"),
}


def check(game, calibration, source, case):
    sys.path.insert(0, str(source))
    from heading import SmelterHeading
    from cave_excavation import applied
    from cave_practice import read_scene, cave_number
    from replay import original
    import polars as pl

    report = json.loads((game / "practice.json").read_bytes())
    day, salt, seconds, role = CASES[case]
    assert (report["game"], report["practice_date"], report["practice_seed_salt"]) == ("cavebots", day, salt)
    pin = json.loads((HERE.parent / "generator-line/packages.json").read_bytes())["scheduled"][role]
    assert report["notebook_sha256"] == pin
    rows = list(map(json.loads, (game / "turns.jsonl").read_text().splitlines()))
    assert [r["frame"] for r in rows] == list(range(4, seconds * 20, 4))
    for previous, current in zip(rows, rows[1:]):
        assert applied(current["previous"], previous["tool"], previous["frame"], current["frame"])
    score, = pl.read_parquet(game / "submission.parquet").to_dicts()
    assert score == report["gateway_row"] and not any(report[k] for k in ("dropped","refused","agent_errors"))
    results = replay(game, SmelterHeading(calibration.read_bytes()), seconds=seconds)
    cameras = {r["frame"]: r for r in json.loads((game / "pictures.json").read_bytes())}
    by_frame = {r["frame"]: r for r in rows}
    counts = report["cave_builds"]
    paid = {item["frame"]: item for item in counts["verified"]}
    assert len(results) == counts["q_presses"]
    for r in results:
        debit = paid.get(r["frame"])
        r["exact_stone_payment"] = None if debit is None else {
            k:debit[k] for k in ("recipe","stone","stone_after","observed_frame")}
        if not r["eligible_smelter"]:
            continue
        r["first_stone_change"] = None
        f = r["frame"]
        for n in range(f+4, min(f+32, rows[-1]["frame"])+1, 4):
            if (n > f+4 and by_frame[n-4]["tool"] != "skip") or cameras[n]["held"]["pointer"] != cameras[f]["held"]["pointer"]:
                break
            for t, key in cameras[n]["recent"]:
                frame = round(t*20)
                if r["delivered_frame"] is None or frame < r["delivered_frame"]:
                    continue
                scene, _, hud = read_scene(original(game, key))
                stone = cave_number(hud, 749) if scene == "battle" else None
                if stone is not None and stone != r["resources"][2]:
                    r["first_stone_change"] = {"frame": frame, "photo": key, "stone": stone}
                    break
            if r["first_stone_change"]:
                break
    return {"seed": report["seed"], "notebook": pin, "decisions": len(rows),
            "verified_prior_actions": len(rows)-1, "official": score, "orders": results}


def archive(game, output):
    rows = list(map(json.loads, (game/"turns.jsonl").read_text().splitlines()))
    cameras = {r["frame"]: r for r in json.loads((game/"pictures.json").read_bytes())}
    files = {"practice.json", "turns.jsonl", "pictures.json", "submission.parquet"}
    for row in rows:
        if (row["tool"], row["params"]) != ("press_key", {"key": "q"}):
            continue
        for f in range(row["frame"], row["frame"]+33, 4):
            if f in cameras:
                files.update("pictures/" + digest + ".jpg" for _, digest in cameras[f]["recent"])
    with output.open("xb") as stream, subprocess.Popen(["zstd","-q","-9","--long=25","-c"],
                                                       stdin=subprocess.PIPE,stdout=stream) as compressor:
        with tarfile.open(fileobj=compressor.stdin,mode="w|") as tar:
            for name in sorted(files):
                path = game/name
                if name.startswith("pictures/"):
                    assert path.stem == sha256(path.read_bytes()).hexdigest()
                entry = tarfile.TarInfo(name)
                entry.size = path.stat().st_size
                with path.open("rb") as contents:
                    tar.addfile(entry,contents)
        compressor.stdin.close()
        if compressor.wait():
            raise RuntimeError("Could not archive the Q cameras")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("game", "reference", "source"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--case", choices=tuple(CASES), required=True)
    parser.add_argument("--archive", type=Path)
    args = parser.parse_args()
    result = check(args.game, args.reference, args.source, args.case)
    if args.archive:
        archive(args.game, args.archive)
    print(json.dumps(result, indent=2))
