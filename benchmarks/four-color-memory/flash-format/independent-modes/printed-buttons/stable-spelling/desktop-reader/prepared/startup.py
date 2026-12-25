"""Time fresh notebook servers and one verified original request in alternating order."""
import json
from pathlib import Path
import re
from statistics import median
import sys
from time import perf_counter

HERE = Path(__file__).resolve().parent
BENCH = next(p for p in HERE.parents if p.name == "benchmarks")
sys.path.insert(0, str(BENCH / "unfamiliar-paddle"))
from camera_replay import camera_turns, participant


def compare(camera, kit, before, after, work, output, pairs=8):
    sys.path[:0] = [str(after / "installed"),str(kit)]
    from kaggle_evaluation.gga_gateway import _parse_action
    work.mkdir()
    rows = []
    expected = {role:json.loads((p / "package.json").read_bytes())["notebook"]
                for role,p in (("cold",before),("prepared",after))}
    for n in range(pairs):
        row = {}
        order = (("cold",before),("prepared",after))
        for role,package in (order if n%2==0 else reversed(order)):
            path = work / (str(n) + "-" + role)
            launch = perf_counter()
            with participant(package/"installed",kit,package/"sdcp-contest.ipynb",path) as (client,identity):
                ready = perf_counter()
                assert identity == expected[role]
                stream = camera_turns(camera,149,client.serialize_request)
                try:
                    turn, context, observation, tools, original = next(stream)
                    assert turn["frame"] == 4
                    sent = perf_counter()
                    answer = client.send("predict", original)
                    complete = perf_counter()
                    assert not (answer.get("meta") or {}).get("error")
                    tool, point = _parse_action(answer)
                    assert tool == "click"
                    row[role] = dict(notebook=identity,wire=context["wire_sha256"],point=point,
                                     start_to_ready_ms=round((ready-launch)*1000,3),
                                     first_reply_ms=round((complete-sent)*1000,3),
                                     start_to_answer_ms=round((complete-launch)*1000,3))
                finally:
                    stream.close()
            if role == "prepared":
                note = re.search(r"Desktop OCR ready=True preparation_ms=([0-9.]+)", (path/"server.log").read_text())
                assert note
                row[role]["prepare_ms"] = float(note[1])
        assert row["cold"]["wire"] == row["prepared"]["wire"] and row["cold"]["point"] == row["prepared"]["point"]
        rows.append(row)
        print(n+1, "paired requests", flush=True)
    summary = {role:{field:round(median(row[role][field] for row in rows),3)
                     for field in ("start_to_ready_ms","first_reply_ms","start_to_answer_ms")}
               for role in ("cold","prepared")}
    delta = median(r["cold"]["first_reply_ms"]-r["prepared"]["first_reply_ms"] for r in rows)
    data = dict(pairs=pairs, summary=summary, median_paired_first_reply_saving_ms=round(delta,3), rows=rows)
    output.write_text(json.dumps(data,indent=2)+"\n")
    print(summary, round(delta,3))


if __name__ == "__main__":
    compare(*(Path(p).resolve() for p in sys.argv[1:]))
