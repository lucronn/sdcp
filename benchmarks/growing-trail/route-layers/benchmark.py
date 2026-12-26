"""Time complete camera decisions and isolated route calls on the same archived positions."""
import argparse
from hashlib import sha256
import gzip
import json
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
from time import thread_time_ns

HERE = Path(__file__).resolve().parent
TRAIL = HERE.parent
BOARDS = ("wide", "holdout")


def read(path):
    return json.loads(path.read_bytes())


def save(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def packed(path, data):
    path.write_bytes(gzip.compress(json.dumps(data, separators=(",", ":")).encode(), mtime=0))


def runtime(package):
    installed = package / "installed"
    return installed if installed.is_dir() else package / "source"


def setup(package, kit, board):
    sys.path[:0] = [str(runtime(package)), str(kit)]
    import agent
    import growing_trail
    assert Path(agent.__file__).resolve() == runtime(package)/"agent.py"
    assert Path(growing_trail.__file__).resolve() == runtime(package)/"growing_trail.py"
    sys.path.extend([str(TRAIL / "long-games"), str(TRAIL)])
    from archived_trail_player import gateway_observations
    from measure_trail import contents
    sys.path.insert(0, str(runtime(package)))

    archive = TRAIL / "vacated" / f"trial-{board}.tar.xz"
    files = contents(archive)
    catalog, observations = gateway_observations(files)
    return agent.Agent(), growing_trail, catalog, list(observations), archive


def trace(package, kit, board, destination):
    player, trail, catalog, observations, archive = setup(package, kit, board)
    original = trail.route
    calls = []
    def record(head, heading, body, food, size, wrap):
        answer = original(head, heading, body, food, size, wrap)
        calls.append((obs.frame, head, heading, sorted(body), food, size, wrap, answer))
        return answer
    trail.route = record
    for obs, _ in observations:
        player.step(obs, catalog)
    packed(destination, dict(archive=digest(archive), calls=calls))
    print(board, len(calls), "pictured route calls", flush=True)


def sample(package, kit, board, positions, prefix):
    player, trail, catalog, observations, archive = setup(package, kit, board)
    cpu = []
    answers = []
    differences = []
    for obs, row in observations:
        start = thread_time_ns()
        reply = player.step(obs, catalog)
        cpu.append(thread_time_ns() - start)
        action = [reply.tool, reply.params]
        answers.append([obs.frame, action])
        if action != [row["tool"], row["params"]]:
            differences.append(obs.frame)
    data = json.loads(gzip.decompress(positions.read_bytes()))
    assert data["archive"] == digest(archive)
    routes = [(frame, (tuple(head), heading, set(map(tuple, body)), tuple(food), tuple(size), wrap), answer)
              for frame, head, heading, body, food, size, wrap, answer in data["calls"]]
    route_cpu = []
    route_differences = []
    for frame, args, expected in routes:
        start = thread_time_ns()
        actual = trail.route(*args)
        route_cpu.append(thread_time_ns() - start)
        if actual != expected:
            route_differences.append(frame)
    raw = prefix.with_suffix(".json.gz")
    packed(raw, dict(frames=[r[0].frame for r in observations], step_ns=cpu,
                     route_frames=[r[0] for r in routes], route_ns=route_cpu))
    result = dict(notebook=digest(package/"sdcp-contest.ipynb"), trail=digest(runtime(package)/"growing_trail.py"),
                  camera=digest(archive), turns=len(cpu), route_calls=len(routes), raw=raw.name, raw_sha256=digest(raw),
                  actions=sha256(json.dumps(answers, sort_keys=True).encode()).hexdigest(),
                  different_actions=len(differences), first_different_action=next(iter(differences), None),
                  different_routes=len(route_differences), first_different_route=next(iter(route_differences), None),
                  step_ns=sum(cpu), route_ns=sum(route_cpu))
    save(prefix.with_suffix(".json"), result)
    print(prefix.name, len(cpu), "turns", result["different_actions"], "different actions", flush=True)


def compare(previous, candidate, kit, out):
    out.mkdir(parents=True)
    packages = dict(previous=previous, candidate=candidate)
    pins = {"previous": read(HERE/"release.json")["notebook"], "candidate": read(HERE/"builds.json")["trial"]["notebook"]}
    for role, pkg in packages.items():
        assert digest(pkg/"sdcp-contest.ipynb") == pins[role]
    runs = {}
    for board in BOARDS:
        positions = out / f"{board}-positions.json.gz"
        subprocess.run([sys.executable, __file__, "trace", previous, kit, board, positions], check=True)
        rows = []
        for index in range(3):
            roles = ["previous", "candidate"]
            if (index + BOARDS.index(board)) % 2:
                roles.reverse()
            pair = {}
            for role in roles:
                prefix = out / f"{board}-{index+1}-{role}"
                subprocess.run([sys.executable, __file__, "sample", packages[role], kit, board, positions, prefix], check=True)
                pair[role] = read(prefix.with_suffix(".json"))
            rows.append(pair)
        equivalent = all(v["turns"] == 2999 and v["different_actions"] == v["different_routes"] == 0
                         for pair in rows for v in pair.values())
        assert all(pair["candidate"]["actions"] == pair["previous"]["actions"] for pair in rows) or not equivalent
        stats = {role:{kind:median(pair[role][kind] for pair in rows) for kind in ("step_ns", "route_ns")}
                 for role in packages}
        gain = {kind:stats["previous"][kind]/stats["candidate"][kind] for kind in ("step_ns", "route_ns")}
        runs[board] = dict(samples=rows, medians=stats, speedup=gain, equivalent=equivalent,
                           passed=equivalent and gain["step_ns"] >= 1/.95 and gain["route_ns"] >= 2)
        print(board, "speedup", gain, "equivalent", equivalent, flush=True)
    save(out/"timing.json", dict(platform=platform.platform(), python=platform.python_version(),
                                 clock="thread_time_ns", boards=runs))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)
    for name, fields in (("trace", ("package", "kit", "board", "destination")),
                         ("sample", ("package", "kit", "board", "positions", "prefix")),
                         ("compare", ("previous", "candidate", "kit", "out"))):
        cmd = sub.add_parser(name)
        for field in fields:
            cmd.add_argument(field, type=str if field == "board" else lambda s: Path(s).resolve())
    args = vars(parser.parse_args())
    globals()[args.pop("mode")](**args)
