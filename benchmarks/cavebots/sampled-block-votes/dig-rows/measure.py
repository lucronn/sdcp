"""Time three independent installed players and check their actual picture reads."""
import argparse
from contextlib import ExitStack
from functools import wraps
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import subprocess
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from benchmark import installed, new_player, observations, timed, verify_maps
from build import PARENT


def read(path):
    return json.loads(path.read_bytes())


def confirmation_reads(module, reference, sequence):
    import jpeg_rows
    player = new_player(module)
    image, tiles = module.cave_image, module.cave_tiles
    views = []
    calls = []
    depth = 0
    requested_board = False

    def trace_image(jpeg, **kw):
        view = image(jpeg, **kw)
        rows = kw.get("requested", ())
        if len(rows) == 3 and rows[-1] == (498, 526):
            views.append(view)
        return view

    def trace_board(view):
        nonlocal requested_board
        if views:
            requested_board = True
        return tiles(view)

    def counted(name, decode):
        @wraps(decode)
        def trace(*args, **kwargs):
            nonlocal depth
            if depth == 0:
                calls.append(name)
            depth += 1
            try:
                return decode(*args, **kwargs)
            finally:
                depth -= 1
        return trace

    rows = []
    with ExitStack() as stack:
        stack.enter_context(patch.object(module, "cave_image", trace_image))
        stack.enter_context(patch.object(module, "cave_tiles", trace_board))
        for owner, name in ((jpeg_rows, "read_rows"), (jpeg_rows, "read_bands"),
                            (jpeg_rows, "read_frame"), (jpeg_rows.SampledRowPlan, "decode")):
            stack.enter_context(patch.object(owner, name, counted(name, getattr(owner, name))))
        for obs, expected in sequence:
            views.clear()
            calls.clear()
            requested_board = False
            order = player.cave.order
            core = player.cave.core
            action = player.step(obs, [])
            assert (action.tool, action.params) == expected
            if not views:
                continue
            captured = calls.copy()
            view, = views
            assert order.action == "dig" and order.delivered and order.pointer_frame == obs.frame
            x, y = order.point
            full = reference.cave_image(obs.image)
            digest = sha256()
            boxes = ((x-6, y-6, x+7, y+7), (x+6, y+31, x+144, y+47), (0, 498, 960, 526))
            for box in boxes:
                rgb = view.crop(box).tobytes()
                assert rgb == full.crop(box).tobytes(), (obs.frame, box)
                digest.update(rgb)
            rows.append({"frame":obs.frame, "point":[x,y], "distance":abs(x-core[0])+abs(y-core[1]),
                         "board":requested_board,
                         "crops":digest.hexdigest(), "decodes":captured})
    return rows


def worker(role, package, selected, kit, course, trial_study):
    sys.path[:0] = [str(package), str(kit)]
    pins = {"selected":PARENT, "purchase":HERE.parent/"purchase", "dig":trial_study}
    expected = read(pins[role]/"package.json")["notebook"]
    assert sha256((package.parent/"sdcp-contest.ipynb").read_bytes()).hexdigest() == expected
    module = installed(package, "cave_player")
    reference = installed(selected, "full_board_reader")
    sequence = observations(course)
    boards, _ = verify_maps(module, reference, sequence)
    proof = {"notebook":expected, "turns":len(sequence), "surveys":len(boards),
             "blocks":len(reference.CAVE_BLOCK_CENTERS),
             "boards_sha256":sha256(json.dumps(boards).encode()).hexdigest(),
             "digs":confirmation_reads(module, reference, sequence)}
    print(json.dumps(proof), flush=True)
    for line in sys.stdin:
        if line.strip() == "time":
            print(json.dumps(timed(module, sequence)), flush=True)


def summary(runs, baseline):
    changes = [100*(1-r["dig"]["total_ms"]/r[baseline]["total_ms"]) for r in runs]
    return {"median_cpu_saved_percent":median(changes), "faster_pairs":sum(x>0 for x in changes)}


def receive(process):
    line = process.stdout.readline()
    if not line:
        raise RuntimeError(f"Participant ended without its report (exit {process.poll()})")
    return json.loads(line)


def compare(installs, kit, course, trial_study):
    players, proofs, runs = {}, {}, []
    with ExitStack() as stack:
        for role, package in installs.items():
            cmd = [sys.executable, __file__, "--worker", role, package, installs["selected"], kit, course, trial_study]
            proc = stack.enter_context(subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True))
            stack.callback(proc.stdin.close)
            players[role] = proc
            proofs[role] = receive(proc)
        for role, proof in proofs.items():
            first = proofs["selected"]
            for key in ("turns","surveys","blocks","boards_sha256"):
                assert proof[key] == first[key]
            for a, b in zip(first["digs"], proof["digs"], strict=True):
                assert all(a[key] == b[key] for key in ("frame","point","distance","board","crops"))
        for index in range(8):
            order = list(players) if index%2 == 0 else list(reversed(players))
            clocks = {}
            for role in order:
                proc = players[role]
                proc.stdin.write("time\n")
                proc.stdin.flush()
                clocks[role] = receive(proc)
            runs.append(clocks)
    for role, proc in players.items():
        if proc.returncode != 0:
            raise RuntimeError(f"{role} exited with {proc.returncode}")
    before, previous = summary(runs, "selected"), summary(runs, "purchase")
    p95 = {role:median(r[role]["p95_ms"] for r in runs) for role in players}
    qualifies = (before["median_cpu_saved_percent"] >= 3 and before["faster_pairs"] >= 6
                 and previous["median_cpu_saved_percent"] > 0 and p95["dig"] <= p95["selected"]*1.1)
    return {"proofs":proofs, "clocks":runs, "against_selected":before, "against_purchase":previous,
            "median_p95_ms":p95, "qualifies":qualifies}


if __name__ == "__main__":
    if sys.argv[1:2] == ["--worker"]:
        worker(sys.argv[2], *map(Path, sys.argv[3:]))
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        for name in ("selected", "purchase", "dig", "kit", "july", "november"):
            parser.add_argument(name, type=Path)
        parser.add_argument("--nearby", action="store_true")
        parser.add_argument("--august", type=Path)
        args = parser.parse_args()
        installs = {"selected":args.selected, "purchase":args.purchase, "dig":args.dig}
        courses = {"july":args.july, "november":args.november}
        if args.august:
            courses["august"] = args.august
        study = HERE / "nearby" if args.nearby else HERE
        print(json.dumps({k:compare(installs, args.kit, path, study) for k,path in courses.items()}, indent=2))
