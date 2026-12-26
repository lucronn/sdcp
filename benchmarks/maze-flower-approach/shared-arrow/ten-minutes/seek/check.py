"""Check the registered lookup, storage, original-camera and fresh organizer requirements."""

import json
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
EXPECTED = {"mac100": (499, 1800), "mac200": (999, 3600), "nov17": (1199, 4320)}


def check(directory=HERE):
    hosts = {host: json.loads((directory / (host + ".json")).read_bytes()) for host in ("mac", "ubuntu")}
    gates = {}
    for host, report in hosts.items():
        assert set(report["cases"]) == set(EXPECTED)
        for name, (count, target) in EXPECTED.items():
            case = report["cases"][name]
            assert case["decisions"] == count and case["target_frame"] == target
            assert case["target_sha256"] == hosts["mac"]["cases"][name]["target_sha256"]
            assert case["original_sha256"] == hosts["mac"]["cases"][name]["original_sha256"]
            assert len(case["checked_boundary_frames"]) == 2 * case["blocks"]
            assert case["checked_boundary_frames"][0] == 4
            assert case["checked_boundary_frames"][-1] == count * 4
            assert all(len(samples) == 4 and min(samples) > 0 for samples in case["lookup_ms"].values())
            ms = {key: median(v) for key,v in case["lookup_ms"].items()}
            speed = ms["original"] / ms["seekable"]
            growth = case["sizes"]["seekable"] / case["sizes"]["original"] - 1
            assert ms == case["median_ms"] and speed == case["speedup"] and growth == case["growth"]
            gates[host + "_" + name] = speed >= 3 and growth <= .15
            assert gates[host + "_" + name] == case["passed"]
        assert report["passed"] == all(report["cases"][k]["passed"] for k in EXPECTED)
        live = json.loads((directory / (host + "-live.json")).read_bytes())
        score = live["score"]
        assert score["notebook"] == json.loads((HERE.parents[3] / "maze-reserves/visible-charge/last-point/candidate.json").read_bytes())["notebook"]
        gates[host + "_fresh_game"] = (
            score["clean"] and score["complete"] and score["seconds"] == 30
            and score["matched"] == score["decisions"] == live["camera"]["decisions"] == 149
            and live["last_frame"] == 596 and len(live["blocks"]) >= 2
            and sum(raw for _,raw in live["blocks"]) == live["camera"]["jpeg_bytes"]
        )
    return gates


if __name__ == "__main__":
    result = check()
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if all(result.values()) else 1)
