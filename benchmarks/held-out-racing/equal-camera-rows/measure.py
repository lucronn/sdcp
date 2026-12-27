"""Compare the installed players on the same verified organizer requests."""
from contextlib import ExitStack
from functools import partial
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
from statistics import median, quantiles
import subprocess
import sys
from time import thread_time_ns

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]


def read(path):
    return json.loads(path.read_bytes())


def sequence(camera):
    from gga.protocol import Observation
    from kaggle_evaluation.core.relay import Client
    driver = run_path(str(BENCH/"unfamiliar-paddle/camera_replay.py"))
    folder, steps = [(f, s) for g, f, s in driver["episodes"](camera) if g == "off_line"][0]
    serialize = partial(Client.serialize_request, None)
    return [(Observation(**obs), tools, [turn["tool"], turn["params"]], ctx["wire_sha256"])
            for turn, ctx, obs, tools, _ in driver["camera_turns"](folder, steps, serialize)]


def audit_pixels(records):
    import numpy as np
    from PIL import Image
    from jpeg_rows import read_half_contrast
    from test_repeated_camera_rows import reference

    photos = {}
    decisions = set()
    for obs, _, _, _ in records:
        decisions.add(sha256(obs.image).digest())
        for _, data in [*obs.history, *obs.frames, (obs.elapsed_s, obs.image)]:
            key = sha256(data).digest()
            photos.setdefault(key, data)
    eligible = {}
    digest = sha256()
    for key, data in sorted(photos.items()):
        with Image.open(BytesIO(data)) as picture:
            size = picture.size
            if size != (640, 640):
                raise ValueError(f"Unexpected course viewport {size}")
            if key in decisions:
                rgb = np.asarray(picture.convert("RGB"))
                changed = np.r_[True, np.any(rgb[1:] != rgb[:-1], axis=(1, 2))]
                last_change = np.maximum.accumulate(np.where(changed, np.arange(size[1]), 0))
                out_y = np.arange(size[1]//2)
                end = np.minimum(size[1]-1, 2*out_y+2)
                prior_start = np.maximum(0, 2*out_y-3)
                eligible[key] = int(np.count_nonzero((out_y > 0) & (last_change[end] <= prior_start)))
        box, expected = reference(data)
        actual = read_half_contrast(data, *size, 0, 2, 45)
        if actual is None or actual[0] != box or (actual[1].tobytes() if actual[1] else None) != expected:
            raise ValueError(f"Measured crop differs from independent bilinear RGB at {key.hex()}")
        digest.update(key)
        digest.update(json.dumps(box).encode())
        digest.update(expected or b"")
    return {"unique_images": len(photos), "rgb_and_bounds_sha256": digest.hexdigest(),
            "decision_rows": sum(320 for _ in records),
            "reusable_decision_rows": sum(eligible[sha256(obs.image).digest()] for obs, *_ in records)}


def run(player, records):
    elapsed = []
    decisions = []
    for obs, tools, expected, wire in records:
        start = thread_time_ns()
        action = player.step(obs, tools)
        elapsed.append(thread_time_ns()-start)
        decisions.append([wire, action.tool, action.params])
    code = json.dumps(decisions, sort_keys=True, separators=(",", ":")).encode()
    return {"total_ms": sum(elapsed)/1e6, "p95_ms": quantiles(elapsed, n=100, method="inclusive")[94]/1e6,
            "actions": sha256(code).hexdigest(),
            "matching_original": sum(row[1:] == record[2] for row, record in zip(decisions, records, strict=True))}


def worker(install, kit, camera):
    sys.path[:0] = [str(install), str(kit), str(HERE)]
    from agent import Agent
    book = install.parent/"sdcp-contest.ipynb"
    pins = read(install.parent/"package.json")
    if sha256(book.read_bytes()).hexdigest() != pins["notebook"] or sha256((install/"agent.py").read_bytes()).hexdigest() != pins["agent"]:
        raise ValueError("Installed player identity differs from its package")
    records = sequence(camera)
    pixels = audit_pixels(records)
    warm = run(Agent(), records)
    print(json.dumps({"decisions": len(records), "matching_original": warm["matching_original"],
                      "actions": warm["actions"], "pixels": pixels}), flush=True)
    for message in sys.stdin:
        if message.strip() == "time":
            print(json.dumps(run(Agent(), records)), flush=True)


def receive(process):
    line = process.stdout.readline()
    if not line:
        raise RuntimeError(f"Measurement worker exited with code {process.poll()}")
    return json.loads(line)


def compare(selected, trial, kit, camera):
    workers = {}
    runs = []
    proofs = {}
    with ExitStack() as stack:
        for role, install in (("selected", selected), ("trial", trial)):
            proc = stack.enter_context(subprocess.Popen(
                [sys.executable, "-B", __file__, "--worker", install, kit, camera],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True))
            stack.callback(proc.stdin.close)
            workers[role] = proc
            proofs[role] = receive(proc)
        if proofs["selected"] != proofs["trial"]:
            raise ValueError("Revised pixels or actions differ on recorded requests")
        for pair in range(8):
            order = list(workers) if pair % 2 == 0 else list(reversed(workers))
            clocks = {}
            for role in order:
                proc = workers[role]
                proc.stdin.write("time\n")
                proc.stdin.flush()
                clock = receive(proc)
                if clock["actions"] != proofs[role]["actions"] or clock["matching_original"] != proofs[role]["matching_original"]:
                    raise ValueError("A timed decision changed after warm-up")
                clocks[role] = {key: clock[key] for key in ("total_ms", "p95_ms")}
            runs.append(clocks)
    if any(proc.returncode != 0 for proc in workers.values()):
        raise RuntimeError("A measurement worker did not exit cleanly")
    savings = [100*(1-pair["trial"]["total_ms"]/pair["selected"]["total_ms"]) for pair in runs]
    p95 = {name: median(pair[name]["p95_ms"] for pair in runs) for name in workers}
    return {"proof": proofs["trial"], "pairs": runs, "median_saved_percent": median(savings),
            "faster_pairs": sum(x>0 for x in savings), "median_p95_ms": p95,
            "qualifies": median(savings) >= 3 and sum(x>0 for x in savings) >= 6 and p95["trial"] <= 1.1*p95["selected"]}


if __name__ == "__main__":
    if sys.argv[1:2] == ["--worker"]:
        worker(*(Path(x).resolve() for x in sys.argv[2:]))
    else:
        print(json.dumps(compare(*(Path(x).resolve() for x in sys.argv[1:])), indent=2))
