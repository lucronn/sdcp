"""Compare the same fitted gesture policy on the Mac and both Kaggle runtimes."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
import tarfile
from tempfile import TemporaryDirectory

from evidence import accepted, digest, photos, read, save
from stage import REPO, STUDY

sys.path.insert(0, str(REPO / "experiments/kaggle_ranked_vision"))
import verify_camera_policies as gpu_check


def regrade_gpu(mode, plan):
    if mode not in gpu_check.local_eligible(plan):
        raise ValueError(f"{mode} did not enter the registered GPU rehearsal")
    ranked, _, _ = gpu_check.checked_case(gpu_check.OUTPUT / mode, plan["ranked"][mode], "gpu_notebook")
    gpu_check.check_practice(mode, ranked, plan)
    callback = read(gpu_check.OUTPUT / f"callback-{mode}.json")
    if callback["ranked_sha256"] != plan["ranked"][mode]["gpu_notebook"]:
        raise ValueError("The packaged callback differs from the registered player")
    fixture_files = gpu_check.practice_files(plan["schedule"])
    if {k: sha256(v).hexdigest() for k, v in fixture_files.items()} != plan["fixture_files"]:
        raise ValueError("The camera referee or game fixtures differ from the GPU registration")
    with TemporaryDirectory() as temp:
        fixture = Path(temp)
        for name, data in fixture_files.items():
            target = fixture / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        imports = [str(fixture / "referee"), str(gpu_check.PRACTICE)]
        sys.path[:0] = imports
        try:
            return gpu_check.regrade(mode, plan, fixture)
        finally:
            for path in imports:
                sys.path.remove(path)


def ledgers(archive_path, archive_hash, member_names):
    if digest(archive_path) != archive_hash:
        raise ValueError(f"Archive identity changed for {archive_path.name}")
    found = {}
    with tarfile.open(archive_path, mode="r|gz") as archive:
        for member in archive:
            if member.name not in member_names:
                continue
            if member.name in found or not member.isfile():
                raise ValueError(f"Invalid ledger member {member.name}")
            data = archive.extractfile(member).read()
            found[member.name] = (sha256(data).hexdigest(), [json.loads(line) for line in data.splitlines()])
    if found.keys() != member_names.keys():
        raise ValueError(f"A registered ledger is missing in {archive_path.name}")
    return {game: found[name] for name, game in member_names.items()}


def agreement(series):
    first, *remaining = series
    shared = first.keys()
    for values in remaining:
        shared = shared & values.keys()
    return dict(shared=len(shared), identical=sum(all(first[f] == v[f] for v in remaining) for f in shared))


def compare(mode):
    plan = gpu_check.checked_plan()
    measured = regrade_gpu(mode, plan)
    cpu = STUDY / "cpu-comparison"
    prior = read(cpu / "comparison.json")
    registered = read(cpu / "registration.json")
    if (digest(cpu / "registration.json") != prior["registration_sha256"]
            or measured["gpu"]["camera_weights"] != plan["weights_sha256"]):
        raise ValueError("Runtime measurements refer to different sources")
    games = set(plan["schedule"])
    if games != set(registered["games"]) or games != measured["games"].keys():
        raise ValueError("CPU and GPU schedules differ")
    cpu_names = {f"episodes/{g}/{mode}/evidence/{g}/turns.jsonl": g for g in games}
    gpu_names = {f"{g}/turns.jsonl": g for g in games}
    sources = {
        "mac": ledgers(cpu / "mac-evidence.tar.gz", prior["archive_sha256"]["mac"], cpu_names),
        "kaggle_cpu": ledgers(cpu / "hosted/outputs/linux-evidence.tar.gz", prior["archive_sha256"]["linux"], cpu_names),
        "kaggle_gpu": ledgers(gpu_check.OUTPUT / "practice" / mode / "hosted/outputs/general-practice.tar.gz",
                              measured["archive_sha256"], gpu_names),
    }
    pairs = {p["game"]: p for p in prior["pairs"] if p["mode"] == mode}
    registrations = {r["game"]: r for r in registered["rows"] if r["mode"] == mode}
    if pairs.keys() != games or registrations.keys() != games:
        raise ValueError("Missing CPU comparison or registration")
    results = {}
    for game, schedule in plan["schedule"].items():
        pair, reg = pairs[game], registrations[game]
        if (any(pair[k] != reg[k] or reg[k] != schedule[k] for k in ("date", "seed", "seconds", "viewport"))
                or any(reg["installed_files"].get(k) != v for k, v in plan["weights_sha256"].items())
                or reg["installed_files"]["camera_policies.py"] != plan["policy_source_sha256"]):
            raise ValueError(f"{game} changed its seed, conditions or fitted policy")
        records = {"mac": pair["mac"], "kaggle_cpu": pair["linux"], "kaggle_gpu": measured["games"][game]}
        controls, confirmed, images, hosts = [], [], [], {}
        for host, record in records.items():
            ledger_hash, rows = sources[host][game]
            issued = {r["frame"]: (r["reply"]["tool"], r["reply"]["params"]) for r in rows}
            followups, pictures = accepted(rows), photos(rows)
            if (record.get("turns_sha256", ledger_hash) != ledger_hash or len(issued) != len(rows)
                    or len(issued) != record["decisions"] or len(followups) != record["accepted_followups"]
                    or pictures[min(pictures)] != record["opening_jpeg"] or record["game_s"] != schedule["seconds"]
                    or record["seed"] != schedule["seed"]):
                raise ValueError(f"{host}/{game} differs from its measured episode")
            controls.append(issued)
            confirmed.append(followups)
            images.append(pictures)
            hosts[host] = {k: record[k] for k in ("points", "decisions", "accepted_followups", "missed_slots", "reply_ms")}
            hosts[host]["turns_sha256"] = ledger_hash
        results[game] = dict(seed=schedule["seed"], seconds=schedule["seconds"], hosts=hosts,
                             matched_opening=len({r["opening_jpeg"] for r in records.values()}) == 1,
                             shared_decisions=agreement(controls), acknowledged_programs=agreement(confirmed),
                             shared_pictures=agreement(images))
    return dict(mode=mode, scope="Fresh decisions on four one-minute public games.",
                cpu_kernel=prior["kernel"], gpu_kernel=measured["rehearsal"],
                cpu_registration=digest(cpu / "registration.json"), gpu_registration=digest(gpu_check.OUTPUT / "plan.json"),
                archive_sha256={**prior["archive_sha256"], "gpu": measured["archive_sha256"]},
                weights=plan["weights_sha256"], games=results)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=gpu_check.MODES)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    result = compare(args.mode)
    save(args.output, result)
    for name, game in result["games"].items():
        print(name, [r["points"] for r in game["hosts"].values()], game["shared_decisions"])
