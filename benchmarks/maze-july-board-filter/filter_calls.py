"""Record which real navigator inputs entered the native filter and which image it reused."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from weakref import WeakKeyDictionary

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "maze-last-flower-move"))
from bench import run_one


def record(runtime, kit, inputs):
    sys.path[:0] = [str(runtime), str(kit)]
    import agent
    import jpeg_rows
    step, read = agent.DungeonNavigator.step, jpeg_rows.MazeBoardFilter.read
    known = WeakKeyDictionary()
    calls = []
    current = None

    def observed_step(self, obs, **kwargs):
        nonlocal current
        current = (obs.frame, sha256(obs.image).hexdigest())
        return step(self, obs, **kwargs)

    def observed_read(self, frame):
        prior = known[self.previous] if self.previous is not None else None
        image = read(self, frame)
        assert image is not None and self.previous is frame
        known[frame] = current
        calls.append(dict(current=current, prior=prior))
        return image

    agent.DungeonNavigator.step = observed_step
    jpeg_rows.MazeBoardFilter.read = observed_read
    result = run_one("candidate", "navigator", runtime, kit, inputs, HERE / "identity.json")
    return dict(controls=result["calls"], actions_sha256=result["sha256"], filter_calls=calls)


if __name__ == "__main__":
    print(json.dumps(record(*map(Path, sys.argv[1:])), separators=(",", ":")))
