"""Replay both notebooks on each original camera and time full participant decisions."""

import gzip
import json
import platform
import sys
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from statistics import median, quantiles
from subprocess import run
from time import perf_counter_ns, thread_time_ns

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "shorter-sideways-driver"
sys.path.insert(0, str(HERE.parent / "refill-reach"))
from reach import CATALOG, load_packets, read


def one_pass(root, source, kit, role):
    sys.path[:0] = [str(source), str(kit)]
    import agent

    assert (
        sha256(Path(agent.__file__).read_bytes()).hexdigest()
        == read(HERE / "builds.json")[role]["agent"]
    )
    schedule = read(PREVIOUS / "courses.json")["primary"]
    prior = read(PREVIOUS / "results.json")["roads"]
    registration = read(PREVIOUS / "expected-paths.json")
    [changed] = [
        n for n in schedule if not prior[n]["predicted_path"]["pictures_matched"]
    ]
    tracks = [("live", name) for name in schedule] + [("reference", changed)]
    output = {}
    cross = []
    for group, name in tracks:
        race = root / group / name / (name + "-trial")
        turns = [
            json.loads(l) for l in (race / "turns.jsonl").read_bytes().splitlines()
        ]
        assert [t["frame"] for t in turns] == list(range(4, 2400, 4))
        player = agent.Agent()
        catalog = None
        cpu = []
        wall = []
        choices = []
        differences = []
        for (packet, restore), turn in zip(load_packets(race), turns, strict=True):
            catalog = packet.get(CATALOG, catalog)
            obs = restore()
            assert (
                obs.frame == turn["frame"] and packet["image"] == turn["image_sha256"]
            )
            start = perf_counter_ns()
            clock = thread_time_ns()
            result = player.step(obs, catalog)
            cpu.append(thread_time_ns() - clock)
            wall.append(perf_counter_ns() - start)
            action = [result.tool, result.params]
            choices.append(action)
            if action != [turn["tool"], turn["params"]]:
                differences.append(obs.frame)
        if role == "release":
            assert not differences
        raw = json.dumps(choices, sort_keys=True, separators=(",", ":")).encode()
        expected = (
            registration[name]["expected_best"]
            if group == "reference"
            else prior[name]["attempts"][prior[name]["selected"]]["trial"]["best"]
        )
        if name == changed:
            cross.append(choices)
        output[group + "/" + name] = {
            "seed": schedule[name],
            "recorded_score": expected,
            "decisions": len(choices),
            "changed_frames": differences,
            "actions_sha256": sha256(raw).hexdigest(),
            "cpu_ns": cpu,
            "wall_ns": wall,
        }
    return {
        "roads": output,
        "different_between_recordings": [
            4 * (i + 1) for i, (a, b) in enumerate(zip(*cross, strict=True)) if a != b
        ],
    }


def profile(root, baseline, candidate, kit, output):
    output.mkdir()
    rounds = []
    for i in range(4):
        order = ["release", "trial"] if i % 2 == 0 else ["trial", "release"]
        samples = {}
        for role in order:
            target = output / f"{i}-{role}.json"
            source = baseline if role == "release" else candidate
            run(
                [sys.executable, __file__, "pass", root, source, kit, role, target],
                check=True,
            )
            samples[role] = read(target)
        rounds.append(samples)
    machine = {
        "platform": platform.platform(),
        "machine": platform.machine(),
        "python": platform.python_version(),
        "orders": ["release-trial", "trial-release"] * 2,
    }
    with (
        (output / "replay-samples.json.gz").open("wb") as raw,
        gzip.GzipFile(fileobj=raw, mode="wb", mtime=0, filename="") as compressed,
    ):
        compressed.write(
            json.dumps(
                {"machine": machine, "rounds": rounds}, separators=(",", ":")
            ).encode()
        )
    return summarize(rounds, machine)


def summarize(rounds, machine):
    assert len(rounds) == 4
    signatures = {}
    stats = {}
    for role in ("release", "trial"):
        total_cpu = []
        total_wall = []
        med_cpu = []
        tail_cpu = []
        for group in rounds:
            sample = group[role]
            roads = {
                n: {k: v for k, v in row.items() if k not in ("cpu_ns", "wall_ns")}
                for n, row in sample["roads"].items()
            }
            signature = {
                "roads": roads,
                "different_between_recordings": sample["different_between_recordings"],
            }
            assert signatures.setdefault(role, signature) == signature
            cpu = [t / 1e6 for r in sample["roads"].values() for t in r["cpu_ns"]]
            wall = [t / 1e6 for r in sample["roads"].values() for t in r["wall_ns"]]
            total_cpu.append(sum(cpu))
            total_wall.append(sum(wall))
            med_cpu.append(median(cpu))
            tail_cpu.append(quantiles(cpu, n=100, method="inclusive")[94])
        stats[role] = {
            "total_cpu_ms": median(total_cpu),
            "total_wall_ms": median(total_wall),
            "median_step_cpu_ms": median(med_cpu),
            "p95_step_cpu_ms": median(tail_cpu),
        }
    return {
        "machine": machine,
        "clock": "thread_time_ns and perf_counter_ns around Agent.step after restoring the observation",
        "behavior": signatures,
        "timing": stats,
    }


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    tasks = p.add_subparsers(dest="task", required=True)
    one = tasks.add_parser("pass")
    for n in ("root", "source", "kit"):
        one.add_argument(n, type=Path)
    one.add_argument("role", choices=("release", "trial"))
    one.add_argument("target", type=Path)
    many = tasks.add_parser("profile")
    for n in ("root", "baseline", "candidate", "kit", "output"):
        many.add_argument(n, type=Path)
    check = tasks.add_parser("check-samples")
    check.add_argument("samples", type=Path)
    a = p.parse_args()
    if a.task == "pass":
        data = one_pass(a.root.resolve(), a.source.resolve(), a.kit.resolve(), a.role)
        a.target.write_text(json.dumps(data))
    elif a.task == "check-samples":
        with gzip.open(a.samples, "rt") as compressed:
            raw = json.load(compressed)
        assert summarize(raw["rounds"], raw["machine"]) == read(HERE / "replay.json")
        print("Four alternating pairs of full-clock decision samples verified.")
    else:
        data = profile(
            *(
                getattr(a, k).resolve()
                for k in ("root", "baseline", "candidate", "kit", "output")
            )
        )
        (a.output / "replay.json").write_text(json.dumps(data, indent=2) + "\n")
        print(data["timing"])
