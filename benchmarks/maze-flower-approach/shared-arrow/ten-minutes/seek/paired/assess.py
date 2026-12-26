"""Check the four original paired clocks and the registered independent Ubuntu storage gates."""
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[4]
FROZEN = "c412ce411666b4a8565af8ed143e7c93a001802d"


def read(file):
    return json.loads(file.read_bytes())


def assess():
    cases = {}
    checks = {}
    matched = 0
    for case in ("mac-short","mac-walk","ubuntu-short","ubuntu-walk"):
        host, family = case.split("-")
        day = "nov19" if case == "ubuntu-walk" else "diagnostic"
        label = f"{host}-{day}"
        study = BENCH / "maze-reserves" / ("short-crossing" if family=="short" else "repeated-walk")
        original = read(study / "archives.json")
        expected = read(study / (label + ".json"))
        entry = read(HERE / (case + ".json"))
        sources = original["pairs"][label]
        players = expected["players"]
        exact = (
            expected["eligible"] and entry["case"]==case and entry["picture_host"]==host
            and entry["original_trial_sha256"]==original["files"][sources["trial-decisions.zst"]]["sha256"]
            and entry["original_camera_bytes"]==sum(original["files"][n]["bytes"] for n in {sources[k] for k in ("parent-decisions.zst","trial-decisions.zst")})
        )
        for role in ("parent","trial"):
            count = players[role]["matched_actions"]
            lookups = entry["lookups"][role]
            exact = (exact and entry["matched"][role]==count==players[role]["delivered"]
                     and entry["scores"][role]==players[role]["pictured_peak"]["score"]
                     and [row["frame"] for row in lookups]==[4,4*(count//2+1),4*count]
                     and all(len(row["jpeg"])==64 for row in lookups))
            matched += entry["matched"][role]
        checks[case+"_replayed"] = exact
        checks[case+"_size"] = entry["compact_camera_and_manifest_bytes"] <= entry["original_camera_bytes"]
        if host=="ubuntu":
            checks[case+"_native"] = entry["git_commit"]==FROZEN and entry["replay_host"].startswith("Linux")
            checks[case+"_restore_under_3s"] = entry["cold_s"] < 3
        cases[case] = {k:entry[k] for k in ("original_camera_bytes","compact_camera_and_manifest_bytes","saved_bytes","manifest_bytes",
                                             "receipt_bytes","cold_s","warm_s","pack_verify_s","matched","scores")}
    ubuntu = [cases[c] for c in ("ubuntu-short","ubuntu-walk")]
    separate = sum(r["original_camera_bytes"] for r in ubuntu)
    compact = sum(r["compact_camera_and_manifest_bytes"] for r in ubuntu)
    checks["ubuntu_aggregate_20_percent"] = compact*100 <= separate*80
    return dict(cases=cases,matched_decisions=matched,native_original_bytes=separate,native_compact_bytes=compact,
                checks=checks,selected=all(checks.values()))


if __name__=="__main__":
    print(json.dumps(assess(), indent=2))
