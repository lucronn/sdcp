"""Record nested spans on the thread actually serving an organizer maze observation."""
from functools import wraps
import gc
from hashlib import sha256
import json
import sys
from threading import local
from time import perf_counter_ns, thread_time_ns


def now():
    return perf_counter_ns(), thread_time_ns()


class Turn:
    def __init__(self):
        self.spans = []
        self.collections = []
        self.active_gc = None
        self.parent = -1
        self.start = now()

    def offset(self):
        wall, cpu = now()
        return [wall - self.start[0], cpu - self.start[1]]


def install(server, stream):
    original_load = server._load_agent
    current = local()
    instrumented = set()

    def gc_event(phase, details):
        turn = getattr(current, "turn", None)
        if turn is None:
            return
        if phase == "start":
            turn.active_gc = [details["generation"], turn.offset()]
        elif phase == "stop" and turn.active_gc is not None:
            turn.collections.append([*turn.active_gc, turn.offset(), details["collected"]])
            turn.active_gc = None

    gc.callbacks.append(gc_event)

    def measure(obj, method, name, only_in=None):
        if (obj, method) in instrumented:
            return
        original = getattr(obj, method)

        @wraps(original)
        def wrapped(*args, **kwargs):
            turn = getattr(current, "turn", None)
            if turn is None:
                return original(*args, **kwargs)
            parent = turn.parent
            if only_in and (parent < 0 or turn.spans[parent][0] != only_in):
                return original(*args, **kwargs)
            index = len(turn.spans)
            record = [name, parent, turn.offset(), None]
            turn.spans.append(record)
            turn.parent = index
            try:
                return original(*args, **kwargs)
            finally:
                record[3] = turn.offset()
                turn.parent = parent

        setattr(obj, method, wrapped)
        instrumented.add((obj, method))

    def load(*args, **kwargs):
        agent = original_load(*args, **kwargs)
        module = sys.modules[type(agent).__module__]
        import jpeg_rows
        from PIL import Image

        measure(module.DungeonNavigator, "step", "navigator")
        measure(module, "dungeon_scene", "scene")
        for method in ("read_hud", "normalize", "read_tiles"):
            measure(module.DungeonReadings, method, method)
        measure(jpeg_rows, "read_rgb_source", "decode")
        for method in ("changed_strips", "rows"):
            measure(jpeg_rows.RGBFrame, method, method, "normalize")
        measure(Image.Image, "resize", "resize", "normalize")
        original_step = agent.step

        def step(obs, tools):
            if not module.dungeon_brief(obs.info):
                return original_step(obs, tools)
            turn = Turn()
            current.turn = turn
            result = None
            try:
                result = original_step(obs, tools)
                return result
            finally:
                current.turn = None
                end = turn.offset()
                row = dict(frame=obs.frame, seconds=obs.elapsed_s, image=sha256(obs.image).hexdigest(),
                           action=[result.tool, result.params] if result is not None else None,
                           end=end, spans=turn.spans, gc=turn.collections,
                           unfinished_gc=turn.active_gc is not None)
                stream.write(json.dumps(row, separators=(",", ":")) + "\n")

        agent.step = step
        return agent

    server._load_agent = load
