"""Rebuild both players, verify the masks, and read the score from every fresh race picture."""
import argparse
import ast
from functools import lru_cache
from hashlib import sha256
import json
from math import ceil
from pathlib import Path
from statistics import median
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "next-refill"))
from runtime import unpack
sys.path.insert(0, str(HERE.parent / "visible-cap"))
from check import check_game

ROLES = ("installed", "candidate")


def read(path):
    return json.loads(path.read_bytes())


def extract(path, dest):
    dest.mkdir()
    with tarfile.open(path) as archive:
        archive.extractall(dest, filter="data")


def native_digest(path):
    cell = next("".join(c["source"]) for c in read(path)["cells"] if c["id"] == "native-helpers")
    call = next(n for n in ast.walk(ast.parse(cell)) if isinstance(n, ast.Call)
                and isinstance(n.func, ast.Name) and n.func.id == "build_native_helpers")
    return {name: sha256(body.encode()).hexdigest() for name, body in ast.literal_eval(call.args[0]).items()}


def profile(samples):
    return dict(median_ms=median(samples) / 1e6, p95_ms=sorted(samples)[ceil(.95 * len(samples)) - 1] / 1e6)


def paired_diagnostic(path, frames, *, pinned=True):
    data = read(path)
    rows = data["samples"]
    assert data["turns"] == len(frames) and data["repeats"] == 5
    assert data["core"] >= 0 if pinned else data["core"] == -1
    assert len(rows) == 5 * len(frames)
    passes = []
    for repeat in range(5):
        section = rows[repeat*len(frames):(repeat+1)*len(frames)]
        for i, (r, first, frame, old, new) in enumerate(section):
            assert r == repeat and first == (repeat + i) % 2 and frame == frames[i]
            assert all(0 < colors <= whole and faults >= 0 for whole, colors, faults in (old, new))
        passes.append([[sum(row[role][metric] for row in section) for metric in range(3)] for role in (3, 4)])
    return dict(core=data["core"], paired_decisions=len(rows),
                median_full_pass_ms=[median(row[r][0] for row in passes)/1e6 for r in (0,1)],
                median_mask_pass_ms=[median(row[r][1] for row in passes)/1e6 for r in (0,1)],
                minor_page_faults=[sum(row[r][2] for row in passes) for r in (0,1)])


def replay_timing(host, archive_game, ids):
    timing = read(HERE / (host + "-timing.json"))
    assert timing["host"] == {"mac": "Darwin", "linux": "Linux"}[host]
    packets = (archive_game / "packets.jsonl").read_bytes()
    assert sha256(packets).hexdigest() == timing["packets_sha256"]
    assert sha256((archive_game / "turns.jsonl").read_bytes()).hexdigest() == timing["turns_sha256"]
    frames = [json.loads(row)["frame"] for row in packets.splitlines()]
    runs = timing["runs"]
    assert len(frames) > 400 and len(runs) == 10
    assert runs[0]["masks"] == runs[1]["masks"] and runs[0]["boards"] == runs[1]["boards"] == len(frames)
    totals = {role: [] for role in ROLES}
    walls = {role: [] for role in ROLES}
    for i, run in enumerate(runs):
        role = run["role"]
        assert role == ROLES[(i + i // 2) % 2] and run["repeat"] == i // 2
        assert [frame for frame, cpu, wall in run["samples"]] == frames
        assert all(min(cpu, wall) > 0 for _, cpu, wall in run["samples"])
        assert timing["sources"][role] == {f: ids[f][role] for f in ("agent.py", "change_scan.py")}
        totals[role].append(sum(cpu for _, cpu, _ in run["samples"]) / 1e6)
        walls[role].extend(wall for _, _, wall in run["samples"])
    cpu_ms = [median(totals[role]) for role in ROLES]
    return dict(frames=len(frames), masks=7 * len(frames), paired_passes=5,
                median_pass_cpu_ms=cpu_ms, reduction_percent=100 * (1 - cpu_ms[1] / cpu_ms[0]),
                decision_wall=[profile(walls[r]) for r in ROLES])


def report(root, sdk=None):
    ids = read(HERE / "builds.json")
    runtimes = {r: unpack(r, root / r, directory=HERE) for r in ROLES}
    included = [HERE.parent / "visible-cap/installed.ipynb", HERE / "candidate.ipynb"]
    helpers = [native_digest(p) for p in included]
    assert set(helpers[0]) == set(helpers[1])
    assert [k for k in helpers[0] if helpers[0][k] != helpers[1][k]] == ["change_grid_v1.so"]
    assert [v["change_grid_v1.so"] for v in helpers] == [ids["sdcp_change_grid.c"][r] for r in ROLES]
    for role, path in runtimes.items():
        assert sha256((path / "change_scan.py").read_bytes()).hexdigest() == ids["change_scan.py"][role]
    subprocess.run([sys.executable, HERE / "test_planes.py", runtimes["candidate"]], check=True, stdout=sys.stderr)
    sys.path.insert(0, str(runtimes["candidate"]))
    import agent

    fresh, old = root / "races", root / "previous"
    extract(HERE / "races.tar.xz", fresh)
    extract(HERE.parent / "orange-motion/races.tar.xz", old)

    @lru_cache(32)
    def picture(key):
        raw = (fresh / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(raw).hexdigest() == key
        return raw

    result = {}
    for host in ("mac", "linux"):
        prior = old / (host + "-installed")
        timed = replay_timing(host, prior, ids)
        summaries, races, openings = [], [], []
        for role in ROLES:
            folder = fresh / (host + "-" + role)
            served = read(HERE / "served.json")[folder.name]
            assert served == {"notebook": ids[role]} | {
                f: ids[f][role] for f in ("agent.py", "change_scan.py", "mask_windows.py")}
            supplied = [json.loads(x)["frame"] for x in (folder / "packets.jsonl").read_bytes().splitlines()]
            missing = sorted(set(range(4, 45 * 20, 4)) - set(supplied))
            summary, turns, packets, opening = check_game(folder, agent, picture, ids[role], 45,
                day="2026-12-29", expected_salt="sdcp-race-planes-" + host, expected_missing=missing)
            for turn, packet in zip(turns, packets[1:]):
                ack = packet["last_action"]
                assert ack["ok"] and ack["tool"] == turn["tool"] and ack["run_frame"] <= packet["frame"]
            summaries.append(summary | dict(missing_frames=missing, relay=profile([t["relay_ms"]*1e6 for t in turns])))
            races.append(turns)
            openings.append(opening)
            if sdk:
                for game in (prior, folder):
                    args = [sys.executable, HERE / "measure.py", "worker", game, runtimes[role], sdk, role, "--inspect"]
                    checked = json.loads(subprocess.check_output(args))
                    if game == prior:
                        expected = read(HERE / (host + "-timing.json"))["runs"][0]["masks"]
                        assert checked["masks"] == expected
        assert summaries[0]["seed"] == summaries[1]["seed"]
        assert openings[0]["layout_sha256"] == openings[1]["layout_sha256"]
        shared = [(a,b) for a,b in zip(*races) if a["image_sha256"] == b["image_sha256"]]
        assert all((a["tool"], a["params"]) == (b["tool"], b["params"]) for a,b in shared)
        result[host] = dict(timing=timed, fresh=summaries, same_pictures_in_order=len(shared),
                            same_actions_in_order=sum((a["tool"],a["params"]) == (b["tool"],b["params"])
                                                      for a,b in zip(*races)))
        if host == "linux":
            frames = [json.loads(line)["frame"] for line in (prior / "packets.jsonl").read_bytes().splitlines()]
            result[host]["paired"] = paired_diagnostic(HERE / "paired-linux.json", frames)
            result[host]["detached_probe"] = paired_diagnostic(HERE / "paired-detached.json", frames)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sdk", type=lambda s: Path(s).resolve())
    args = parser.parse_args()
    with TemporaryDirectory() as tmp:
        print(json.dumps(report(Path(tmp), args.sdk), indent=2))
