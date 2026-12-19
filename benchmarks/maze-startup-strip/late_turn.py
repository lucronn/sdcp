"""Account for the later missed July decision on the same image and key in both Linux games."""
from hashlib import sha256
import gzip
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def measure():
    both={}
    inputs={}
    for role in ("parent","candidate"):
        bundle=json.loads(gzip.decompress((HERE/"games"/f"linux-july-{role}.json.gz").read_bytes()))
        payload=gzip.decompress((HERE/"games"/f"linux-july-{role}-clocks.jsonl.gz").read_bytes())
        assert sha256(payload).hexdigest()==bundle["sources"]["decision-timings.jsonl"]
        clocks=[json.loads(line) for line in payload.splitlines()]
        turns=bundle["turns"]
        for record,r in zip(clocks,turns,strict=True):
            assert (record["frame"],record["seconds"],record["agent_thread_cpu_ns"],record["agent_wall_ns"],record["relay_ms"]) == (
                r["frame"],r["seconds"],r["agent_cpu_ns"],r["agent_wall_ns"],r["relay_ms"])
            assert record["ok"] and record["agent_clock"]["end_ns"]-record["agent_clock"]["start_ns"]==r["agent_wall_ns"]
        i=next(i for i,r in enumerate(turns) if r["frame"]==520)
        r,nxt,clock=turns[i],turns[i+1],clocks[i]
        parts=clock["intervals"]
        assert parts["elapsed_ns"]==sum(parts[k] for k in ("prepare_ns","ready_to_agent_ns","agent_ns","agent_to_return_ns"))
        assert parts["agent_ns"]==r["agent_wall_ns"]
        inputs[role]=[(a["image_sha256"],a["tool"],a["params"]) for a in turns[:i+1]]
        cpu=r["agent_cpu_ns"]
        spent=dict(prepare=parts["prepare_ns"],ready_to_handler=parts["ready_to_agent_ns"],handler_cpu=cpu,
                   handler_wall_minus_thread_cpu=parts["agent_ns"]-cpu,return_to_gateway=parts["agent_to_return_ns"])
        assert sum(spent.values())==parts["elapsed_ns"] and all(x>=0 for x in spent.values())
        if role=="candidate":
            gap=clock["following_gap"]
            assert gap["receipt"]==nxt["previous"]
            assert gap["count"]==1 and gap["first"]==gap["last"]==524
            assert gap["accounting"] in bundle["practice"]["decision_grid"]["gap_receipts"]
            assert gap["accounting"]["wall_limit_ms_range"]==[150.,150.] and gap["accounting"]["wall_clock_only"]==1
        else:
            assert "following_gap" not in clock and nxt["frame"]==524
        both[role]=dict(frame=r["frame"],picture=r["image_sha256"],key=r["params"]["key"],next_frame=nxt["frame"],
                        total_ms=round(parts["elapsed_ns"]/1e6,3),breakdown_ms={k:round(t/1e6,3) for k,t in spent.items()})
    assert inputs["candidate"]==inputs["parent"] and len(inputs["parent"])==130
    a,b=both.values()
    diff={k:round(b["breakdown_ms"][k]-a["breakdown_ms"][k],3) for k in b["breakdown_ms"]}
    return dict(identical_pictures_and_controls=130,issued_frame=520,wall_budget_ms=150,
                participants=both,extra_ms=round(b["total_ms"]-a["total_ms"],3),extra_by_interval_ms=diff)


if __name__=="__main__":
    print(json.dumps(measure(),indent=2))
