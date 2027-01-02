"""Repeat the exact pointing comparison on the shared Ubuntu organizer."""

from argparse import ArgumentParser
from datetime import UTC, datetime
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import shlex
import subprocess
import tarfile

from live import HERE, OUT, OWNED, RELEASE, ROOT, digest, jam, read, seed

from build_hosted_judge import runner_files
from judge_schedule import camera_sources
from experiments.kaggle_ranked_vision.owned_policy.matched_ubuntu import ubuntu_ssh


STUDY = OUT / "pointing-transfer"
CAMERA = OWNED / "pointer-review/live/runner"
SCORING = ROOT / "experiments/kaggle_scoring"
REMOTE = "/tmp/sdcp-owned-policy-a424c16c1698"
ARENA = HERE.parent / "measured_controls/arena.py"
JUNO_ENTRY = "Shooter/junojs/index.html"
KITE_ENTRY = "Arcade/kite_crossing/index.html"


def launcher(lanes):
    base = (OWNED / "v8-controls/linux/play-independent.sh").read_text()
    runtime = base[base.index("runtime="):base.index("registration=")]
    renderer = base[base.index("export PLAYWRIGHT_BROWSERS_PATH"):base.index("exec 8>")]
    script = ["#!/usr/bin/env bash\nset -euo pipefail\n", runtime, renderer,
              'identity=$1\ncd "${0%/*}"\nexport SDCP_OWNED_WEIGHTS_ROOT="$PWD/mount"\n',
              f'exec 8>{shlex.quote(REMOTE + "/ensemble-panel.lock")}\nflock 8\n',
              'python="$runtime/env/bin/python"\n',
              'if [[ ! -s runtime.json ]]; then\n    "$python" -Bu arena.py prepare "$identity"\nfi\n']
    for index, (affinity, lane) in enumerate(lanes.items()):
        script.append("(\n")
        for game, arm in lane["order"]:
            path = f"capture/{game}/{arm}"
            script.extend((f"    if [[ ! -s {path}/receipt.json ]]; then\n",
                           f"        if [[ -d {path} ]]; then mv {path} partial-{game}-{arm}-$(date +%s); fi\n",
                           f'        taskset -c {affinity} "$python" -Bu -c '
                           f'\'from arena import play; import sys; play(*sys.argv[1:])\' "$identity" {game} {arm}\n',
                           "    fi\n"))
        script.append(f") &\npid{index}=$!\n")
    script.append('status=0\nwait "$pid0" || status=$?\nwait "$pid1" || status=$?\nexit "$status"\n')
    return "".join(script).encode()


def moth_case():
    release = read(RELEASE)
    game = "moth_watch"
    spec = release["registry"]["games"][game]
    gym = HERE.parents[3] / ".state/kaggle-local-judge-20261231/gym-v3"
    reader_source = jam.bind(gym / "readers.json", release["gym"]["files"]["readers.json"])
    reader = read(reader_source)[game]
    assets = {name.removeprefix("games/"): identity for name, identity in release["gym"]["files"].items()
              if name.startswith("games/Shooter/moth_watch/")}
    if reader["sha256"] != assets[reader["path"]]:
        raise ValueError("The Moth Watch reader no longer identifies the released game asset")
    return (game, "0-3", spec["entry"], spec, spec["viewport"], None, None,
            assets, gym / "games", reader["js"]), reader["path"]


def enroll(work, projected=None, *, fresh=False):
    stock_path = STUDY / "stock-registration.json"
    kite_path = STUDY / "kites/registration.json"
    stock, kite = read(stock_path), read(kite_path)
    if (stock["players"] != kite["players"] or kite["fps"] != 20 or kite["decision_grid"] != 4
            or kite["game_seconds"] != stock["seconds"] or kite["organizer"] != read(RELEASE)["organizer"]["commit"]):
        raise ValueError("The original player identities or organizer clocks differ")
    cases = [("junojs", "0-3", JUNO_ENTRY, stock["spec"], stock["viewport"], stock["salt"], stock["seeds"]["junojs"],
              {name.removeprefix("data/extra_games/"): identity for name, identity in stock["files"].items()
               if name.startswith("data/extra_games/Shooter/junojs/")},
              jam.DATASET / "data/extra_games",
              "if (typeof _player === 'undefined') return {state: 'loading', value: 0};"
              "return {state: 'playing', value: Number(_player.score) || 0};"),
             ("kite_crossing", "4-7", KITE_ENTRY, kite["games"]["kite_crossing"]["spec"],
              kite["games"]["kite_crossing"]["viewport"], kite["cases"]["holdout"]["salt"],
              kite["cases"]["holdout"]["seed"], kite["games"]["kite_crossing"]["assets"], STUDY / "fixture-source/games",
              "return {state: 'playing', value: Number(globalThis.kiteBest) || 0};")]
    lanes = {"0-3": dict(cpus=list(range(4)), order=[["junojs", arm] for arm in ("parent", "refit")]),
             "4-7": dict(cpus=list(range(4, 8)), order=[["kite_crossing", arm] for arm in kite["cases"]["holdout"]["order"]])}
    players = stock["players"].copy()
    reader_paths = {}
    if fresh:
        if projected is None:
            raise ValueError("Fresh transfer needs the sealed projected participant")
        moth, reader_paths["moth_watch"] = moth_case()
        cases.insert(0, moth)
        players = {"parent": players["parent"], "combined": projected}
        lanes["0-3"]["order"] = [["moth_watch", arm] for arm in ("parent", "combined")] + [
            ["junojs", arm] for arm in ("combined", "parent")]
        lanes["4-7"]["order"] = [["kite_crossing", arm] for arm in ("combined", "parent")]
    elif projected is not None:
        players = {"combined": projected}
        for lane in lanes.values():
            lane["order"] = [[lane["order"][0][0], "combined"]]
    games, arms = {}, {}
    files = runner_files(CAMERA, camera_sources(CAMERA))
    for game, lane, entry, rule, viewport, salt, number, assets, base, oracle in cases:
        if fresh:
            prior_seed = number
            salt = "sdcp-pointer-delivery-confirmation-20270102-" + game
            number = seed(game, salt)
            moth_priors = ([case["seed"] for case in read(OUT / "three-seed-summary.json")["clean_pairs"].values()]
                           if game == "moth_watch" else [])
            if number in [prior_seed, read(RELEASE)["seeds"].get(game), *moth_priors]:
                raise ValueError("A fresh transfer seed repeats a known plate")
        if rule["entry"] != entry or seed(game, salt) != number or rule["published"]:
            raise ValueError("The same anonymous game and seed must be used on Ubuntu")
        day = (datetime.fromtimestamp(stock["clock_ms"] / 1000, UTC).date().isoformat()
               if game == "junojs" else kite["clock_date"])
        reader_path = reader_paths.get(game, entry)
        games[game] = dict(spec=rule, viewport=viewport, assets=assets, lane=lane, seed=number, salt=salt,
                           seconds=stock["seconds"], clock_date=day,
                           reader=dict(path=reader_path, sha256=assets[reader_path], replace=[], js=oracle))
        for name, identity in assets.items():
            files["assets/" + name] = jam.bind(base / name, identity).read_bytes()
    for arm, row in players.items():
        files[f"{arm}.ipynb"] = jam.bind(Path(row["path"]), row["sha256"]).read_bytes()
        arms[arm] = {key: row[key] for key in ("sha256", "installed")}
    mount_paths = {Path(row["weight_mount"]) for row in players.values()}
    if len(mount_paths) != 1:
        raise ValueError("All arms must load the same numbered model input")
    mount, = mount_paths
    manifest = mount / "sdcp-vision-weights.json"
    available = read(manifest)
    for name, identity in available["files"].items():
        if any(row["installed"][name] != identity for row in players.values()):
            raise ValueError("The mounted weight differs from the notebook")
        files["mount/" + name] = jam.bind(mount / name, identity).read_bytes()
    files["mount/" + manifest.name] = manifest.read_bytes()
    for name in ("judge_schedule.py", "local_judge.py", "owned_policy/panel.py"):
        files[f"experiments/kaggle_scoring/{name}"] = (SCORING / name).read_bytes()
    arena = ARENA.read_text()
    capture = "organizer(game, folder, port, fixture, plan)"
    if arena.count(capture) != 1:
        raise ValueError("The organizer wrapper changed its clock entry point")
    arena = arena.replace(capture, 'organizer(game, folder, port, fixture, plan | {"clock_date": entry["clock_date"]})')
    files.update({"arena.py": arena.encode(), "release.json": RELEASE.read_bytes(), "play.sh": launcher(lanes)})
    work.mkdir(parents=True, exist_ok=True)
    record = work / "registration.json"
    timestamp = read(record)["registered_utc"] if record.exists() else datetime.now(UTC).isoformat()
    registration = dict(registered_utc=timestamp, clock_date=kite["clock_date"], fps=kite["fps"],
                        decision_grid=kite["decision_grid"], games=games, arms=arms, lanes=lanes,
                        original_registrations={"junojs": digest(stock_path), "kite_crossing": digest(kite_path)},
                        files={name: sha256(data).hexdigest() for name, data in sorted(files.items())})
    if fresh:
        registration["selection"] = (
            "Require matched opening cameras, complete 60-second clocks and the full input grid. "
            "The projected player must gain on at least one game and lose on none. "
            "An acknowledged projected click must precede a gain in a pictured score.")
        registration["published_source_study"] = digest(STUDY / "published-delivery-projection.json")
    jam.seal(record, registration)
    files["registration.json"] = record.read_bytes()
    archive = work / "ubuntu-bundle.tar.gz"
    if not archive.exists():
        with tarfile.open(archive, "x:gz") as bundle:
            for name, data in sorted(files.items()):
                member = tarfile.TarInfo(name)
                member.size = len(data)
                bundle.addfile(member, BytesIO(data))
    with tarfile.open(archive) as bundle:
        if bundle.getnames() != sorted(files) or any(bundle.extractfile(name).read() != data for name, data in files.items()):
            raise ValueError("The Ubuntu archive differs from its enrollment")
    return archive, digest(record)


def play(work, projected=None, *, fresh=False):
    archive, identity = enroll(work, projected, fresh=fresh)
    destination = f"{REMOTE}/pointing-{identity[:16]}"
    ssh = [*ubuntu_ssh(), "-o", "ServerAliveInterval=12", "-o", "ServerAliveCountMax=5"]
    shell = ["rtk", "proxy", *ssh, "vps"]
    transfer = ["rtk", "proxy", "rsync", "-a", "--partial", "-e", shlex.join(ssh)]
    subprocess.run([*shell, f"mkdir -p {destination}"], check=True)
    subprocess.run([*transfer, str(archive), f"vps:{destination}/"], check=True)
    print(f"Ubuntu pointing registration {identity}. Waiting for the shared organizer.", flush=True)
    result = subprocess.run([*shell, f"cd {destination} && tar -xzf {archive.name} && bash {destination}/play.sh {identity}"])
    paths = ("runtime.json", "capture/")
    local = [f"vps:{destination}/./{path}" for path in paths]
    collected = subprocess.run([*transfer, "-R", *local, str(work) + "/"])
    result.check_returncode()
    collected.check_returncode()


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--projected", type=Path)
    args = cli.parse_args()
    play(STUDY / ("ubuntu-projected" if args.projected else "ubuntu-exact-v2"),
         read(args.projected) if args.projected else None)
