"""Replay a pending building purchase with its inventory and board decoded together."""
from collections import Counter
from contextlib import ExitStack
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys
from time import thread_time_ns
from types import SimpleNamespace
from unittest.mock import patch
from benchmark import installed, new_player


def pictures(folder):
    practice = json.loads((folder / "practice.json").read_text())
    assert not any(practice[k] for k in ("dropped","refused","agent_errors"))
    camera = json.loads((folder / "pictures.json").read_text())
    assert len(camera) == practice["steps"]
    info = camera[0]["info"]

    @lru_cache(maxsize=12)
    def current(key):
        data = (folder / "pictures" / (key + ".jpg")).read_bytes()
        if sha256(data).hexdigest() != key:
            raise ValueError("Changed camera JPEG")
        return data

    with (folder / "turns.jsonl").open() as lines:
        for row, line in zip(camera,lines,strict=True):
            turn = json.loads(line)
            assert row["frame"] == turn["frame"] and row["image"] == turn["image_sha256"]
            obs = SimpleNamespace(frame=turn["frame"], elapsed_s=turn["seconds"], held=row["held"],
                                  info={**info,"remaining_s":practice["game_s"]-row["seconds"]},
                                  image=current(row["image"]), last_action=turn["previous"],
                                  frames=[(t,current(k)) for t,k in row["recent"]])
            yield obs, (turn["tool"], turn["params"])


def sweep(modules, folder, reverse, retain_frames):
    import jpeg_rows
    players = {name:new_player(module) for name,module in modules.items()}
    clocks = Counter()
    decoder_calls = Counter()
    affected = []
    boards, eligible = {}, {}
    active = None
    depth = 0

    def decoder(fn):
        def call(*a,**kw):
            nonlocal depth
            if depth == 0:
                reads[active] += 1
            depth += 1
            try:
                return fn(*a,**kw)
            finally:
                depth -= 1
        return call

    def mode(name, fn):
        def read(jpeg, **kw):
            order = players[name].cave.order
            if kw.get("resource_first") and order is not None and order.action == "build":
                eligible[name] = True
                if name == "together":
                    kw.update(resource_first=False, packed=True)
            return fn(jpeg,**kw)
        return read

    def board(name, fn):
        def survey(view):
            result = fn(view)
            if eligible[name]:
                boards[name] = result
            return result
        return survey

    with ExitStack() as stack:
        for obj, name in ((jpeg_rows,"read_rows"), (jpeg_rows,"read_bands"), (jpeg_rows,"read_frame"),
                          (jpeg_rows.SampledRowPlan,"decode")):
            stack.enter_context(patch.object(obj,name,decoder(getattr(obj,name))))
        for name, module in modules.items():
            stack.enter_context(patch.object(module,"cave_image",mode(name,module.cave_image)))
            stack.enter_context(patch.object(module,"cave_tiles",board(name,module.cave_tiles)))
        turns = 0
        for turns,(obs, recorded) in enumerate(pictures(folder),1):
            eligible = dict.fromkeys(modules, False)
            reads, times = Counter(), {}
            boards.clear()
            order = list(modules)
            if (len(affected) + reverse) % 2:
                order.reverse()
            for name in order:
                active = name
                start = thread_time_ns()
                action = players[name].step(obs, [])
                times[name] = thread_time_ns() - start
                if (action.tool,action.params) != recorded:
                    raise ValueError(f"{name} differs from the original at {obs.frame}")
            assert eligible["separate"] == eligible["together"]
            if eligible["separate"]:
                assert boards.get("separate") == boards.get("together")
                old, new = (players[name].cave for name in ("separate","together"))
                assert old.hud_pixels == new.hud_pixels and old.hud_balances == new.hud_balances
                affected.append(obs.frame)
                clocks.update(times)
                decoder_calls.update(reads)
    return {"turns":turns, "affected":len(affected), "frames":affected if retain_frames else None,
            "outer_decoder_calls":dict(decoder_calls), "affected_cpu_ms":{k:v/1e6 for k,v in clocks.items()}}


if __name__ == "__main__":
    install,kit,august,november=map(Path,sys.argv[1:])
    sys.path[:0]=[str(install),str(kit)]
    modules={key:installed(install,key+"_build_probe") for key in ("separate","together")}
    results={}
    for label,folder in (("august",august),("november",november)):
        passes=[sweep(modules,folder,i%2,i==0) for i in range(4)]
        results[label]={"passes":passes, "median_affected_cpu_saved_percent":median(
            100*(1-p["affected_cpu_ms"]["together"]/p["affected_cpu_ms"]["separate"]) for p in passes)}
    print(json.dumps(results,indent=2))
