"""Reconcile the full clock, every original frame and reply, and both timing clocks on the new road."""

from hashlib import sha256
from math import ceil
from pathlib import Path
from statistics import median
import sys
from replay import IDS, REG, ROLES, lines, read, save


def summary(values):
    return dict(
        median=round(median(values), 6),
        p95=round(sorted(values)[ceil(0.95 * len(values)) - 1], 6),
    )


def native(root):
    by = {}
    history = {}
    for role in ROLES:
        audit = read(root / (role + "-audit.json"))
        race = root / ("geometry-" + role)
        receipt = read(race / "practice.json")
        assert (
            receipt["notebook_sha256"] == IDS[role]["notebook"]
            and receipt["source_sha256"] == IDS[role]["agent"]
        )
        assert (
            receipt["practice_racing_layout"]["seed"] == REG["seed"]
            and audit["seconds"] == REG["seconds"]
        )
        turns = lines(race / "turns.jsonl")
        clocks = lines(race / "decision-timings.jsonl")
        assert len(turns) == len(clocks) == audit["matched"]
        cpu = []
        relay = []
        for row, clock in zip(turns, clocks, strict=True):
            assert (
                row["frame"] == clock["frame"]
                and row["relay_ms"] == clock["relay_ms"]
                and clock["ok"]
            )
            cpu.append(clock["agent_thread_cpu_ns"] / 1e6)
            relay.append(clock["relay_ms"])
        photos = {}
        for pkt in lines(race / "packets.jsonl"):
            for seconds, key in pkt["frames"]:
                tick = round(seconds * 20)
                assert photos.setdefault(tick, key) == key
        assert len(photos) == audit["camera_frames"]
        for key in set(photos.values()):
            assert (
                sha256((race / "pictures" / (key + ".jpg")).read_bytes()).hexdigest()
                == key
            )
        controls = {r["frame"]: [r["tool"], r["params"]] for r in turns}
        peak = receipt["racing_peak_picture"]
        assert sha256((race / peak["image"]).read_bytes()).hexdigest() == peak["sha256"]
        assert peak["score"] == audit["hud_best"]
        history[role] = controls, photos
        by[role] = dict(
            complete=audit["complete"],
            controls=audit["turns"],
            pictures=len(photos),
            layout=audit["layout"],
            crash_frames=audit["crash_frames"],
            printed_cards=audit["printed_scores"],
            peak=peak["score"],
            peak_image=peak["sha256"],
            final=audit["final"],
            raw=audit["raw"],
            saved=audit["saved"],
            cpu=summary(cpu),
            gateway=summary(relay),
        )
    a, b = (by[r] for r in ROLES)

    def compare(index):
        left, right = (history[r][index] for r in ROLES)
        return dict(
            total=len(left.keys() | right.keys()),
            matched=sum(left[k] == right[k] for k in left.keys() & right.keys()),
        )

    controls, photos = compare(0), compare(1)
    clock = all(
        r["complete"] and r["controls"] == 599 and r["pictures"] == 2396
        for r in by.values()
    )
    equivalent = (
        clock
        and controls == dict(total=599, matched=599)
        and photos == dict(total=2396, matched=2396)
    )
    outcomes = all(
        a[key] == b[key]
        for key in (
            "layout",
            "crash_frames",
            "printed_cards",
            "peak",
            "peak_image",
            "final",
            "raw",
            "saved",
        )
    )
    assert a["raw"] is b["raw"] is None and a["saved"] == b["saved"] == 0
    gates = dict(
        clock=clock,
        every_control_and_picture=equivalent,
        outcomes=outcomes,
        cpu=b["cpu"]["median"] < a["cpu"]["median"],
        gateway=b["gateway"]["median"]
        <= REG["gateway_max_ratio"] * a["gateway"]["median"],
    )
    return dict(
        roles=by,
        controls=controls,
        pictures=photos,
        gates=gates,
        passed=all(gates.values()),
    )


if __name__ == "__main__":
    r = native(Path(sys.argv[1]))
    out = Path(sys.argv[2])
    if "--check" in sys.argv:
        assert r == read(out)
    else:
        save(out, r)
    print(r)
