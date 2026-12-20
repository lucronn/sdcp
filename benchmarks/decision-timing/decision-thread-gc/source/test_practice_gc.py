import gc
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from types import SimpleNamespace
from unittest import TestCase
from uuid import uuid4

from practice_clock_file import mapped_events
from practice_timing import time_agent_calls


class DecisionGarbageCollectionTests(TestCase):
    def test_worker_collection_errors_and_unmeasured_threads(self):
        enabled = gc.isenabled()
        gc.disable()
        self.addCleanup(gc.enable if enabled else gc.disable)
        original = list(gc.callbacks)
        clock = uuid4().hex

        def decide(obs, _):
            if obs.frame == 4:
                cycle = []
                cycle.append(cycle)
                del cycle
                gc.collect(2)
                return "right"
            if obs.frame == 8:
                other = Thread(target=gc.collect, args=(2,))
                other.start()
                other.join()
                return "skip"
            gc.collect(0)
            raise RuntimeError("failed decision")

        server = SimpleNamespace(_load_agent=lambda: SimpleNamespace(step=decide))
        with TemporaryDirectory() as tmp:
            calls = Path(tmp) / "clocks"
            spans = Path(tmp) / "gc"
            with time_agent_calls(server, calls, session=clock, gc_path=spans):
                agent = server._load_agent()
                self.assertEqual(agent.step(SimpleNamespace(frame=4, elapsed_s=.2), []), "right")
                gc.collect(2)
                self.assertEqual(agent.step(SimpleNamespace(frame=8, elapsed_s=.4), []), "skip")
                with self.assertRaisesRegex(RuntimeError, "failed decision"):
                    agent.step(SimpleNamespace(frame=12, elapsed_s=.6), [])
            events = [json.loads(line) for line in spans.read_bytes().splitlines()]
            timers = [json.loads(line) for line in calls.read_bytes().splitlines()]
        self.assertEqual(gc.callbacks, original)
        self.assertEqual([r["ok"] for r in events], [True, True, False])
        self.assertEqual([[s["generation"] for s in r["intervals"]] for r in events], [[2], [], [0]])
        self.assertGreaterEqual(events[0]["intervals"][0]["collected"], 1)
        for row, timer in zip(events, timers, strict=True):
            self.assertEqual(row["frame"], timer["frame"])
            self.assertEqual(row["seconds"], timer["seconds"])
            self.assertEqual(row["ok"], timer["ok"])
            self.assertEqual({k: row[k] for k in ("session", "start_ns", "end_ns")}, timer["agent_clock"])
            for span in row["intervals"]:
                self.assertTrue(row["start_ns"] <= span["start_ns"] <= span["end_ns"] <= row["end_ns"])
                self.assertLessEqual(span["thread_cpu_ns"], timer["agent_thread_cpu_ns"])

    def test_option_absent_leaves_the_collection_hooks_alone(self):
        server = SimpleNamespace(_load_agent=lambda: SimpleNamespace(step=lambda *args: "skip"))
        hooks = list(gc.callbacks)
        with TemporaryDirectory() as tmp:
            with time_agent_calls(server, Path(tmp) / "clocks"):
                self.assertEqual(gc.callbacks, hooks)
                server._load_agent().step(SimpleNamespace(frame=4, elapsed_s=.2), [])
            self.assertEqual([f.name for f in Path(tmp).iterdir()], ["clocks"])

    def test_mapped_clocks_keep_the_same_decision_boundaries(self):
        session = uuid4().hex
        server = SimpleNamespace(_load_agent=lambda: SimpleNamespace(step=lambda *args: "skip"))
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            spans = folder / "gc"
            with time_agent_calls(server, folder / "agent-timings.bin", session=session,
                                  mapped=True, gc_path=spans):
                worker = server._load_agent()
                for _ in range(2):
                    worker.step(SimpleNamespace(frame=4, elapsed_s=.2), [])
            with mapped_events(folder, session) as reader:
                clocks = [json.loads(reader.readline())["agent_clock"] for _ in range(2)]
            records = [json.loads(line) for line in spans.read_bytes().splitlines()]
            self.assertEqual([r["frame"] for r in records], [4, 4])
            self.assertEqual(clocks, [{k:r[k] for k in ("session", "start_ns", "end_ns")} for r in records])
            self.assertLess(clocks[0]["end_ns"], clocks[1]["start_ns"])
