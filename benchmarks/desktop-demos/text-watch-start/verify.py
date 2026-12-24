"""Independently score the published browser receipts against the earlier native editor crops."""
from hashlib import sha256
import json
from math import ceil
from pathlib import Path
from statistics import median
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent


def verify(receipt):
    archive = HERE.parent / "first-changed-text"
    rows = json.loads((archive / "holdout.json").read_bytes())["results"]
    known = {(r["trial"], r["group"]): r for r in rows}
    readings = json.loads(receipt.read_bytes())
    samples = readings["rows"]
    assert len(samples) == 62
    with ZipFile(archive / "watch-patches.zip") as patches:
        for i, sample in enumerate(samples):
            warm, index = divmod(i, 31)
            assert sample["warm"] == bool(warm) and sample["occluded"] == (index == 30)
            assert sample["selection_ms"] == (0, 50, 200)[index % 3]
            reversed_order = readings.get("reversed_order", False)
            assert sample["order"] == (["revised", "earlier"] if (warm+index+reversed_order)%2 else ["earlier", "revised"])
            expected_row = rows[index % len(rows)]
            assert known[sample["trial"],sample["edit"]] == expected_row
            earlier, revised = sample["earlier"], sample["revised"]
            assert earlier["prepare_http"] == 403 and revised["prepare_http"] == 204
            for key in ("evidence", "crops", "browser", "png_sha256"):
                assert earlier[key] == revised[key]
            for run in (earlier, revised):
                assert 0 <= run["arming_ms"] and run["visible_ack_ms"] > 0
            if sample["occluded"]:
                assert earlier["evidence"] == {"status":"interrupted"} and earlier["crops"] == 1
                continue
            expected = expected_row["methods"]["text"]
            evidence = earlier["evidence"]
            assert evidence["status"] == "changed_text" and earlier["crops"] == 2
            assert [evidence["baseline_frame"], evidence["frame_id"]] == ["1","2"]
            assert evidence["pixel_sha256"] == expected["pixels"]
            assert evidence["text"] == earlier["browser"]["words"] == expected["text"]
            assert evidence["bounds"] == expected["changed"] and evidence["context_bounds"] == expected["bounds"]
            png = patches.read(expected["image"])
            assert sha256(png).hexdigest() == earlier["png_sha256"]

    for group in ("cold","warm"):
        subset = [r for r in samples if not r["occluded"] and r["warm"] == (group == "warm")]
        assert len(subset) == 30 and {r["app"] for r in subset} == {"mousepad","gnome-text-editor"}
        for mode in ("earlier","revised"):
            times = sorted(r[mode]["visible_ack_ms"] for r in subset)
            reference = readings["summary"][group][mode]
            assert reference["median_ms"] == median(times)
            assert reference["p95_ms"] == times[ceil(.95*len(times))-1]
            assert reference["max_arming_ms"] == max(r[mode]["arming_ms"] for r in subset)
            for delay in (0,50,200):
                assert reference["by_selection_ms"][str(delay)] == median(
                    r[mode]["visible_ack_ms"] for r in subset if r["selection_ms"] == delay)
    cold, warm = (readings["summary"][s] for s in ("cold","warm"))
    assert readings["qualification"] == (cold["revised"]["median_ms"] <= .75*cold["earlier"]["median_ms"]
                                        and warm["revised"]["p95_ms"] <= 1.05*warm["earlier"]["p95_ms"])
    linux = json.loads((HERE/"linux.json").read_bytes())
    assert linux["worker_sha256"] == sha256((HERE/"ocr_worker.py").read_bytes()).hexdigest()
    assert {(r["trial"],r["edit"]) for r in linux["rows"]} == set(known)
    assert linux["matched"] == len(linux["rows"]) == 24
    assert all(r["worker"] == r["command"] for r in linux["rows"])
    startup = json.loads((HERE/"startup.json").read_bytes())
    assert len(startup["rows"]) == 10
    assert startup["median"] == {m:median(r[m] for r in startup["rows"]) for m in ("worker","stock")}
    print(json.dumps({"passed_thresholds": readings["qualification"], **readings["summary"]}, indent=2))


if __name__ == "__main__":
    import sys
    verify(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "results.json")
