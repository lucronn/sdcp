"""Replay two installed Cavebots readers and time their complete decisions."""
import argparse
from hashlib import sha256
from importlib import util
import json
from pathlib import Path
from statistics import median, quantiles
import sys
from time import thread_time_ns
from types import SimpleNamespace


def load(path):
    return json.loads(path.read_bytes())


def installed(directory, label):
    contents = (directory / "agent.py").read_bytes()
    book = load(directory.parent / "sdcp-contest.ipynb")
    cells = ["".join(cell["source"]).partition("\n") for cell in book["cells"]]
    script, = [body for head, _, body in cells if head == "%%writefile agent.py"]
    if script.rstrip("\n") != contents.decode().rstrip("\n"):
        raise ValueError(f"{label} agent differs from its notebook")
    spec = util.spec_from_file_location(label, directory / "agent.py")
    module = util.module_from_spec(spec)
    sys.modules[label] = module
    spec.loader.exec_module(module)
    return module


def observations(folder):
    record = load(folder / "practice.json")
    rows = load(folder / "pictures.json")
    lines = (folder / "turns.jsonl").read_text().splitlines()
    if record["steps"] != 449 or len(rows) != record["steps"] or any(
            record[k] for k in ("agent_errors", "refused", "dropped")):
        raise ValueError(f"Incomplete course at {folder}")
    info = rows[0]["info"]
    photos = {}

    def jpeg(key):
        if key not in photos:
            data = (folder / "pictures" / (key + ".jpg")).read_bytes()
            if sha256(data).hexdigest() != key:
                raise ValueError(f"Damaged photo at {key}")
            photos[key] = data
        return photos[key]

    sequence = []
    for index, (row, line) in enumerate(zip(rows, lines, strict=True), 1):
        turn = json.loads(line)
        if (row["frame"] != turn["frame"] or row["frame"] != 4 * index or
                row["image"] != turn["image_sha256"] or row["seconds"] != turn["seconds"]):
            raise ValueError(f"Camera and recorded move disagree on turn {index}")
        frames = [(t, jpeg(k)) for t, k in row["recent"]]
        obs = SimpleNamespace(elapsed_s=row["seconds"], frame=row["frame"], frames=frames,
                              image=jpeg(row["image"]), held=row["held"], last_action=turn["previous"],
                              info={**info, "remaining_s": record["game_s"] - row["seconds"]})
        sequence.append((obs, (turn["tool"], turn["params"])))
    return sequence


def new_player(module):
    if hasattr(module, "cave_sample_vote"):
        module.cave_sample_vote.cache_clear()
    return module.Agent()


def verify_maps(module, reference, sequence):
    player = new_player(module)
    reader = module.cave_tiles
    boards = []
    survey_ns = []
    photo = None

    def checked(view):
        start = thread_time_ns()
        result = reader(view)
        survey_ns.append(thread_time_ns() - start)
        # Full proportional resize and the scalar five-probe vote on every square.
        expected = reference.cave_tiles(reference.cave_image(photo.image))
        if result != expected:
            raise ValueError(f"Board disagrees with original camera at frame {photo.frame}")
        boards.append([photo.frame, sorted(result.items())])
        return result

    module.cave_tiles = checked
    try:
        for photo, receipt in sequence:
            action = player.step(photo, [])
            if (action.tool, action.params) != receipt:
                raise ValueError(f"Move differs at frame {photo.frame}")
    finally:
        module.cave_tiles = reader
    return boards, sum(survey_ns) / 1e6


def timed(module, sequence):
    player = new_player(module)
    clocks = []
    for obs, receipt in sequence:
        start = thread_time_ns()
        action = player.step(obs, [])
        clocks.append(thread_time_ns() - start)
        if (action.tool, action.params) != receipt:
            raise ValueError(f"Timed move differs at frame {obs.frame}")
    return {"total_ms": sum(clocks) / 1e6,
            "p95_ms": quantiles(clocks, n=100, method="inclusive")[94] / 1e6}


def compare(modules, reference, sequence):
    boards = {}
    survey = {}
    for name, module in modules.items():
        boards[name], survey[name] = verify_maps(module, reference, sequence)
    if not boards["selected"] or boards["selected"] != boards["trial"]:
        raise ValueError("Different ordered board surveys")
    stats = modules["trial"].cave_sample_vote.cache_info()
    runs = []
    for k in range(8):
        names = list(modules) if k % 2 == 0 else list(reversed(modules))
        runs.append({name: timed(modules[name], sequence) for name in names})
    saved = median(100*(r["selected"]["total_ms"]-r["trial"]["total_ms"]) /
                   r["selected"]["total_ms"] for r in runs)
    before, after = (median(r[name]["p95_ms"] for r in runs) for name in modules)
    wins = sum(r["trial"]["total_ms"] < r["selected"]["total_ms"] for r in runs)
    return {"turns": len(sequence), "surveys": len(boards["trial"]),
            "tiles_per_survey": len(reference.CAVE_BLOCK_CENTERS),
            "board_ledger_sha256": sha256(json.dumps(boards["trial"]).encode()).hexdigest(),
            "cache": stats._asdict(), "survey_cpu_single_pass_ms": survey, "paired_runs": runs,
            "median_paired_cpu_saved_percent": saved, "pairs_faster": wins,
            "median_p95_ms": {"selected": before, "trial": after},
            "qualifies": saved >= 3 and wins >= 6 and after <= 1.1 * before}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("selected", "trial", "kit", "july", "november"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    sys.path[:0] = [str(args.selected), str(args.kit)]
    original = installed(args.selected, "reference_cave_agent")
    modules = {"selected": installed(args.selected, "selected_cave_agent"),
               "trial": installed(args.trial, "trial_cave_agent")}
    results = {}
    for name in ("july", "november"):
        results[name] = compare(modules, original, observations(getattr(args, name)))
    print(json.dumps(results, indent=2))
