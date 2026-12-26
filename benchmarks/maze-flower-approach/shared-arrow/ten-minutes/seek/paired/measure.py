"""Measure a paired release, materialize its original cameras and reproduce the original score."""
from argparse import ArgumentParser
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
from time import perf_counter

HERE = Path(__file__).resolve().parent
TEN = HERE.parents[1]
BENCH = TEN.parents[2]
QUAL = TEN.parent / "pictured-landings/qualification"
sys.path[:0] = [str(QUAL), str(TEN)]
from audit import ledger
from camera_stream import frame_at
from restore_pair import restore_member

SHORT = BENCH / "maze-reserves/short-crossing"
WALK = BENCH / "maze-reserves/repeated-walk"
CASES = {"mac-short": (SHORT,"mac","diagnostic"), "mac-walk": (WALK,"mac","diagnostic"),
         "ubuntu-short": (SHORT,"ubuntu","diagnostic"), "ubuntu-walk": (WALK,"ubuntu","nov19")}
PATCH_RELEASE = "contest-paired-cameras"


def read(path):
    return json.loads(path.read_bytes())


def save(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n")


def original_assets(study, label, assets, pair):
    original = read(study / "archives.json")
    sources = original["pairs"][label]
    pair.mkdir(parents=True)
    assets.mkdir(parents=True, exist_ok=True)
    pins = {}
    for logical, name in sources.items():
        path = restore_member(name, original, assets)
        (pair / logical).hardlink_to(path)
        pins[logical] = {k: original["files"][name][k] for k in ("bytes", "sha256")}
    save(pair / "archives.json", pins)
    return original


def compact_index(packed, original, label):
    """Keep original release names for the base and receipts so they need no second upload."""
    sources = original["pairs"][label]
    files = {name: original["files"][name] for name in set(sources.values())}
    result = dict(pairs={label: dict(sources)}, files=files)
    trial = packed["sources"]["trial-decisions.zst"]
    virtual = packed.get("virtual", {}).get(trial)
    if virtual:
        trial_name = sources["trial-decisions.zst"]
        del files[trial_name]
        patch = virtual["patch"]
        files[patch] = {**packed["files"][patch], "release": PATCH_RELEASE}
        result["virtual"] = {trial_name: {**virtual, "reference": sources["parent-decisions.zst"]}}
    return result


def measure(case, work, assets, packages=None):
    study,host,day = CASES[case]
    label = f"{host}-{day}"
    pair, bundle, cache = (work / d for d in ("pair","encoded","cache"))
    original = original_assets(study, label, assets, pair)
    started = perf_counter()
    subprocess.run([sys.executable, SHORT / "archives.py", pair, label, bundle, "--compact"], check=True)
    pack_s = perf_counter() - started
    packed = read(bundle / (label + "-archives.json"))
    index = compact_index(packed, original, label)
    manifest = work / (case + "-index.json")
    save(manifest, index)
    cache.mkdir()
    for name in index["files"]:
        source = bundle / name if (bundle / name).exists() else assets / name
        (cache / name).hardlink_to(source)
    sources = index["pairs"][label]
    trial = sources["trial-decisions.zst"]
    virtual = index.get("virtual", {}).get(trial)
    times = []
    for _ in range(2):
        started = perf_counter()
        restored = restore_member(trial, index, cache)
        times.append(perf_counter() - started)
    study_args = ["--packages", packages] if packages else []
    replay = work / "restored"
    subprocess.run([sys.executable, study / "restore.py", host, day, cache, replay, "--index", manifest, *study_args], check=True)
    score = read(replay / "evidence/score.json")
    if score != read(study / (label + ".json")) or not score["eligible"]:
        raise ValueError("The compact archive did not reproduce the original scorecard")
    seek_checks = {}
    for role in ("parent","trial"):
        name = sources[role + "-decisions.zst"]
        rows = ledger(replay / "games" / role)
        checks = []
        for item in (rows[0],rows[len(rows)//2],rows[-1]):
            number = item["frame"]
            _,raw = frame_at(cache / name, rows, number)
            _,before = frame_at(assets / name, rows, number)
            digest = sha256(raw).hexdigest()
            if raw != before or digest != item["image_sha256"]:
                raise ValueError(f"Different original {role} JPEG at {number}")
            checks.append(dict(frame=number,jpeg=digest))
        seek_checks[role] = checks
    base = sources["parent-decisions.zst"]
    camera_names = {base,trial}
    original_bytes = sum(original["files"][n]["bytes"] for n in camera_names)
    stored = {base,virtual["patch"]} if virtual else camera_names
    compact_bytes = manifest.stat().st_size + sum(index["files"][n]["bytes"] for n in stored)
    result = dict(case=case, picture_host=host, replay_host=platform.platform(), git_commit=os.environ.get("GITHUB_SHA"),
                  zstd=subprocess.check_output(["zstd","--version"],text=True).strip(), original_camera_bytes=original_bytes,
                  compact_camera_and_manifest_bytes=compact_bytes, manifest_bytes=manifest.stat().st_size,
                  saved_bytes=original_bytes-compact_bytes, receipt_bytes=index["files"][sources["practice-records.tar.gz"]]["bytes"],
                  cold_s=times[0], warm_s=times[1], pack_verify_s=pack_s, physical_cameras=sorted(stored),
                  restored_trial=trial, original_trial_sha256=original["files"][trial]["sha256"],
                  matched={r:v["matched_actions"] for r,v in score["players"].items()},
                  scores={r:v["pictured_peak"]["score"] for r,v in score["players"].items()}, lookups=seek_checks)
    save(work/"measurement.json", result)
    # A release needs only the new verified difference and the index. Both original games remain available.
    publish=work/"publish"
    publish.mkdir()
    (publish/manifest.name).hardlink_to(manifest)
    if virtual:
        (publish/virtual["patch"]).hardlink_to(bundle/virtual["patch"])
    return result


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("case", choices=CASES)
    cli.add_argument("work", type=Path)
    cli.add_argument("--assets", type=Path, help="Previously downloaded original game files")
    cli.add_argument("--packages", type=Path, help="Previously staged and verified original notebooks")
    args = cli.parse_args()
    root=args.work.resolve()
    print(json.dumps(measure(args.case,root,args.assets.resolve() if args.assets else root/"original-assets",args.packages),indent=2))
