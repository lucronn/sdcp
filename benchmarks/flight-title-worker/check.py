"""Recalculate recorded playback identity, decision hashes, timing ratios and the cost at first use."""
import gzip
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
CAPTURES = HERE.parent / "flight-decode-wait"


def get(path):
    return json.loads(gzip.decompress(path.read_bytes()) if path.suffix == ".gz" else path.read_bytes())


def check(host):
    ids = get(HERE / "identity.json")
    foundation = get(HERE / "foundation.json")
    assert ids["parent"] == foundation["selected"]
    assert sha256((HERE / "decoder.patch").read_bytes()).hexdigest() == ids["patch"]
    assert [(r["script"],r["exit"]) for r in foundation["ordered_runtime_gates"]] == [
        (f"tests/verify_phase_{n}.sh",0) for n in range(1,7)]
    paired = get(HERE/(host+".json"))
    use = get(HERE/("first-use-"+host+".json"))
    assert paired["host"] == use["host"] == host
    assert len(paired["pairs"]) == len(use["raw_pairs"]) == 7
    counts, cost_at_use = {}, {}
    for name in ("mac","linux"):
        original = get(CAPTURES/(name+"-game.json.gz"))
        captured = original["captured"]
        assert len(captured) == foundation["captures"][name]["turns"] == len(original["turns"])
        actions = [r["action"] for r in captured]
        canonical = json.dumps(actions,separators=(",",":"),sort_keys=True).encode()
        ack_hash = sha256(canonical).hexdigest()
        status = paired["checks"][name]
        for role in ("parent","candidate"):
            observed = status[role]
            assert observed["turns"] == len(captured) and observed["digest"] == ack_hash
            assert all(r["worker"] == (role=="parent") for r in observed["opening_and_worker_start"][:2])
        first_use = next(i for i,r in enumerate(captured) if "positions" in r["timing"])
        frame = captured[first_use]["obs"]["frame"]
        assert frame == status["candidate"]["opening_and_worker_start"][-1]["frame"] == use["captures"][name]["first_use_frame"]
        counts[name] = len(captured)
        cost_at_use[name] = {}
        for role in ("parent","candidate"):
            med = use["captures"][name]["medians"][role]
            rows = [r[role][name] for r in use["raw_pairs"]]
            assert all(r["scheduled_frames"] == med["scheduled_frames"] for r in rows)
            assert med["scheduled_frames"] == ([frame] if role=="candidate" else [r["obs"]["frame"] for r in captured[:first_use+1]])
            for field in ("first_use_ms","callback_total_ms","process_cpu_ms"):
                assert med[field] == round(median(r[field] for r in rows),3)
            cost_at_use[name][role] = med["first_use_ms"]
    cpu, wall = [], []
    for n,pair in enumerate(paired["pairs"]):
        assert pair["order"] == (["candidate","parent"] if n%2==0 else ["parent","candidate"])
        def total(role, turns, field):
            return sum(pair["timings"][role][game][turns][field] for game in counts)
        ratio = total("candidate","2","cpu_ns")/total("parent","2","cpu_ns")
        delay = total("candidate","10","elapsed_ns")/total("parent","10","elapsed_ns")
        assert ratio==pair["title_cpu_ratio"] and delay==pair["first_ten_wall_ratio"]
        cpu.append(ratio)
        wall.append(delay)
    cpu_change,wall_change = median(cpu),median(wall)
    assert round(100*(cpu_change-1),2)==paired["title_cpu_change_percent"]
    assert round(100*(wall_change-1),2)==paired["first_ten_wall_change_percent"]
    passed = cpu_change <= .85 and wall_change <= 1.05
    assert passed==paired["passed_timing"]
    return dict(host=host,full_actions_preserved=counts,first_use_frame=frame,
                title_cpu_percent=paired["title_cpu_change_percent"],
                first_ten_elapsed_percent=paired["first_ten_wall_change_percent"],
                first_use_ms_by_recording=cost_at_use,passed_registered_replay=passed)


if __name__=="__main__":
    print(json.dumps(check(sys.argv[1]),indent=2))
