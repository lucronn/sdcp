"""Compare full participant decisions and independently trace the search for the grid."""

import gzip
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import subprocess
import sys

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "repeated-faces"))
from measure import one

ROLES = ("previous", "trial")


class GridAudit:
    def __init__(self, agent):
        self.turns = []
        self.events = None
        self.last = None
        self.square_list = None
        self.searching = False
        self.searches = self.reused = 0
        self.peak_sample_bytes = 0
        original_step = agent.Agent.step
        original_grid = agent.sliding_geometry
        original_board = agent.sliding_board
        original_observation = agent.SlidingPuzzle.observed_board
        sampled_name = (
            "sampled_square_faces"
            if hasattr(agent, "sampled_square_faces")
            else "square_faces"
        )
        original_squares = getattr(agent, sampled_name)

        def step(actor, observation, tools):
            self.events = []
            answer = original_step(actor, observation, tools)
            self.turns.append(
                [observation.frame, self.events, answer.tool, answer.params]
            )
            return answer

        def squares(*args, **kwargs):
            faces = original_squares(*args, **kwargs)
            if self.searching:
                self.square_list = faces
            return faces

        def grid(image, *args):
            sample = image.resize(
                (image.width // 2, max(1, image.height // 2)), Image.Resampling.BOX
            )
            identity = sample.size, sample.tobytes()
            self.searching = True
            self.square_list = None
            try:
                result = original_grid(image, *args)
            finally:
                self.searching = False
            did_search = self.square_list is not None
            if did_search:
                self.searches += 1
                self.last = identity, self.square_list
            else:
                self.reused += 1
                assert self.last is not None and self.last[0] == identity
                self.square_list = self.last[1]
            if args and args[0].sample is not None:
                self.peak_sample_bytes = max(
                    self.peak_sample_bytes, len(args[0].sample[1])
                )
            self.events.append(
                [
                    "grid",
                    list(sample.size),
                    sha256(identity[1]).hexdigest(),
                    self.square_list,
                    result,
                    did_search,
                ]
            )
            return result

        def board(image, geometry, *args):
            result = original_board(image, geometry, *args)
            self.events.append(["board", geometry, result])
            return result

        def observed(puzzle, image, now):
            result = original_observation(puzzle, image, now)
            self.events.append(
                [
                    "observed",
                    result,
                    puzzle.geometry,
                    puzzle.confirmed_geometry,
                    puzzle.pending_recovery,
                ]
            )
            return result

        agent.Agent.step = step
        setattr(agent, sampled_name, squares)
        agent.sliding_geometry = grid
        agent.sliding_board = board
        agent.SlidingPuzzle.observed_board = observed


def audit(package, kit, camera, dest):
    modules = (
        package / "installed"
        if (package / "installed").exists()
        else package / "source"
    )
    sys.path[:0] = [str(modules), str(kit)]
    import agent

    ledger = GridAudit(agent)
    result = one(package, kit, camera)
    with gzip.open(dest, "wt") as f:
        json.dump(ledger.turns, f, separators=(",", ":"))
    assert len(ledger.turns) == result["turns"]
    result.update(
        searches=ledger.searches,
        reused=ledger.reused,
        peak_sample_bytes=ledger.peak_sample_bytes,
    )
    return result


def compare_traces(folder):
    records = []
    for role in ROLES:
        with gzip.open(folder / (role + ".json.gz"), "rt") as f:
            records.append(json.load(f))
    grids = boards = 0
    for before, after in zip(*records, strict=True):
        af, ae, *aa = before
        bf, be, *ba = after
        assert (af, aa) == (bf, ba), af
        for old, new in zip(ae, be, strict=True):
            if old[0] == "grid":
                assert old[-1] is True and old[:-1] == new[:-1], af
                grids += 1
            else:
                assert old == new, af
                boards += old[0] == "board"
    return dict(
        grid_requests=grids, board_reads=boards, identical_decisions=len(records[0])
    )


def panel(previous, trial, kit, camera, folder):
    folder.mkdir(parents=True)
    packages = dict(zip(ROLES, (previous, trial)))

    def run(role, mode):
        args = [sys.executable, __file__, mode, packages[role], kit, camera]
        if mode == "audit":
            args.append(folder / (role + ".json.gz"))
        return json.loads(subprocess.check_output(args))

    checked = {role: run(role, "audit") for role in ROLES}
    exact = compare_traces(folder)
    assert checked["previous"]["response_digest"] == checked["trial"]["response_digest"]
    assert (
        checked["previous"]["searches"]
        == checked["trial"]["searches"] + checked["trial"]["reused"]
        == exact["grid_requests"]
    )
    assert checked["trial"]["peak_sample_bytes"] <= 256 * 1024
    timings = []
    for i in range(6):
        pair = {}
        for role in ROLES if i % 2 == 0 else ROLES[::-1]:
            raw = run(role, "time")
            for key in ("agent", "notebook", "response_digest", "turns"):
                assert raw[key] == checked[role][key]
            pair[role] = raw
        timings.append(pair)
    medians = {
        role: {
            key: median(row[role][key] for row in timings)
            for key in ("cpu_ms", "wall_ms", "first_reply_ms")
        }
        for role in ROLES
    }
    saving = 100 * (1 - medians["trial"]["cpu_ms"] / medians["previous"]["cpu_ms"])
    report = dict(
        exact=exact,
        checked=checked,
        timing_pairs=timings,
        medians=medians,
        percent_less_cpu=saving,
    )
    (folder / "result.json").write_text(json.dumps(report, indent=2) + "\n")
    print(camera.name, exact, round(saving, 2), flush=True)


if __name__ == "__main__":
    mode = sys.argv[1]
    paths = [Path(s).resolve() for s in sys.argv[2:]]
    if mode == "panel":
        panel(*paths)
    elif mode == "audit":
        print(json.dumps(audit(*paths)))
    elif mode == "time":
        print(json.dumps(one(*paths)))
    else:
        raise ValueError(mode)
