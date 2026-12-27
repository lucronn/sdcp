"""Attribute Cavebots decision CPU to outermost current-picture decoder calls."""
from collections import Counter
from contextlib import ExitStack
import json
from pathlib import Path
import sys
from time import thread_time_ns
from unittest.mock import patch
from benchmark import installed, new_player, observations


def profile(module, sequence):
    import jpeg_rows
    ns, counts, turns, by_order = Counter(), Counter(), Counter(), Counter()
    player = new_player(module)
    active = False
    total = 0
    reads = []
    def measured(name, original):
        def call(*args, **kwargs):
            nonlocal active
            if active:
                return original(*args, **kwargs)
            active = True
            before = thread_time_ns()
            try:
                return original(*args, **kwargs)
            finally:
                ns[name] += thread_time_ns() - before
                counts[name] += 1
                reads.append(name)
                active = False
        return call

    with ExitStack() as stack:
        for obj, name in ((jpeg_rows, "read_rows"), (jpeg_rows, "read_bands"),
                          (jpeg_rows, "read_frame"), (jpeg_rows.SampledRowPlan, "decode")):
            stack.enter_context(patch.object(obj, name, measured(name, getattr(obj, name))))
        for obs, receipt in sequence:
            reads.clear()
            order = player.cave.order
            action = order.action if order else "no pending order"
            start = thread_time_ns()
            result = player.step(obs, [])
            total += thread_time_ns() - start
            if (result.tool, result.params) != receipt:
                raise ValueError(f"Move differs at frame {obs.frame}")
            turns[tuple(reads)] += 1
            by_order[action, tuple(reads)] += 1
    return {"turns":len(sequence), "total_cpu_ms":total/1e6, "decoder_cpu_ms":sum(ns.values())/1e6,
            "decoder_percent":100*sum(ns.values())/total, "calls":dict(counts),
            "by_decoder_ms":{k:v/1e6 for k,v in ns.items()},
            "reads_per_turn":[{"sequence":list(k),"turns":v} for k,v in turns.items()],
            "reads_by_pending_order":[{"order":action,"sequence":list(names),"turns":n}
                                      for (action,names),n in by_order.items()]}


if __name__ == "__main__":
    source, kit, july, nov = map(Path, sys.argv[1:])
    sys.path[:0] = [str(source),str(kit)]
    agent = installed(source,"profiled_cave_agent")
    results = {}
    for name, course in (("july",july),("november",nov)):
        sequence = observations(course)
        results[name] = [profile(agent,sequence) for _ in range(3)]
    print(json.dumps(results,indent=2))
