"""Run both notebook saves and the original four-game organizer with one offline participant."""

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROSTER = HERE.parent
CELL_RUNNER = ROSTER.parent / "rehearse.py"
sys.path.insert(0, str(ROSTER))
from retain import retain


def save(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")


def output(*cmd):
    return subprocess.check_output(cmd, text=True).strip()


def bind(source, dest, writable=False):
    return ["--volume", f"{source}:{dest}:" + ("rw" if writable else "ro")]


def runtime(image):
    code = """
from importlib.metadata import version
import json, os, platform, subprocess, pathlib
p = pathlib.Path
shell, = [s for s in p('/opt/browsers').rglob('*') if s.name in ('headless_shell','chrome-headless-shell') and s.is_file()]
print(json.dumps(dict(os=platform.freedesktop_os_release()['PRETTY_NAME'],architecture=platform.machine(),
    python=platform.python_version(),kernel=platform.release(),cpus=len(os.sched_getaffinity(0)),
    memory_total_kib=int(next(s.split()[1] for s in p('/proc/meminfo').read_text().splitlines() if s.startswith('MemTotal:'))),
    cpu_max=p('/sys/fs/cgroup/cpu.max').read_text().strip(),memory_max=p('/sys/fs/cgroup/memory.max').read_text().strip(),
    playwright=version('playwright'),browser=subprocess.check_output([shell,'--version'],text=True).strip(),
    browser_sha256=subprocess.check_output(['sha256sum',shell],text=True).split()[0])))
"""
    machine = json.loads(
        output(
            "docker", "run", "--rm", "--network", "none", image, "python", "-c", code
        )
    )
    machine["image_id"] = output(
        "docker", "image", "inspect", "--format", "{{.Id}}", image
    )
    machine["runner"] = os.environ.get("RUNNER_ARCH")
    machine["workflow_run"] = os.environ.get("GITHUB_RUN_ID")
    assert machine["architecture"] == platform.machine()
    return machine


def arguments(root, image, role, work, mount, network):
    args = [
        "docker",
        "run",
        "--network",
        network,
        "--cap-drop",
        "ALL",
        "--shm-size",
        "1g",
        "--user",
        f"{os.getuid()}:{os.getgid()}",
        "--workdir",
        "/kaggle/working",
    ]
    args += bind(work, "/kaggle/working", True) + bind(
        root / "shared", "/kaggle/shared", True
    )
    args += bind(root / "hosts", "/etc/hosts")
    if role == "gateway":
        args += bind(root / "kit", mount)
        args += ["-e", "GGA_HEADLESS=1", "-e", "PYTHONPATH=" + mount]
    else:
        for package in ("gga", "kaggle_evaluation"):
            args += bind(root / "kit" / package, mount + "/" + package)
        args += bind(root / "sdcp-contest.ipynb", "/entry.ipynb") + bind(
            CELL_RUNNER, "/rehearse.py"
        )
    if role in ("participant", "gateway"):
        args += ["-e", "KAGGLE_IS_COMPETITION_RERUN=1"]
    return args


def log_container(name, dest):
    with dest.open("w") as log:
        subprocess.run(["docker", "logs", name], stdout=log, stderr=subprocess.STDOUT)


def wait_for_participant(name):
    probe = "import socket; socket.create_connection(('127.0.0.1',50051),.5).close()"
    deadline = time.monotonic() + 100
    while time.monotonic() < deadline:
        if output("docker", "inspect", "-f", "{{.State.Running}}", name) != "true":
            raise RuntimeError("Participant exited before opening the organizer relay")
        if (
            subprocess.run(
                ["docker", "exec", name, "python", "-c", probe],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            ).returncode
            == 0
        ):
            return
        time.sleep(0.5)
    raise TimeoutError("Participant did not listen in 100 seconds")


def play(root, image):
    machine = runtime(image)
    save(root / "machine.json", machine)
    (root / "hosts").write_text("127.0.0.1 localhost inference_server gateway\n")
    (root / "shared").mkdir()
    raw = root / "raw"
    raw.mkdir()
    nested = "/kaggle/input/competitions/generalist-gaming-agent"
    flat = "/kaggle/input/generalist-gaming-agent"
    start = time.monotonic()
    launch = {
        "started_utc": datetime.now(timezone.utc).isoformat(),
        "schedule_overrides": {},
    }
    for role, mount in (("save-competition", nested), ("save-dataset", flat)):
        work = raw / role
        work.mkdir()
        cmd = arguments(root, image, role, work, mount, "none")
        with (work / "process.log").open("w") as log:
            subprocess.run(
                cmd + ["--rm", image, "python", "/rehearse.py", "--cells"],
                check=True,
                stdout=log,
                stderr=subprocess.STDOUT,
                timeout=120,
            )
    server = raw / "participant"
    gateway = raw / "gateway"
    server.mkdir()
    gateway.mkdir()
    name = "sdcp-stock-" + str(os.getpid())
    cmd = arguments(root, image, "participant", server, nested, "none")
    output(*cmd, "--name", name, "--detach", image, "python", "/rehearse.py", "--cells")
    try:
        wait_for_participant(name)
        args = arguments(root, image, "gateway", gateway, nested, "container:" + name)
        subprocess.run(
            args
            + [
                "--rm",
                image,
                "python",
                "-c",
                "import socket; assert socket.gethostbyname('inference_server') == '127.0.0.1'; "
                "socket.create_connection(('inference_server',50051),2).close()",
            ],
            check=True,
        )
        with (gateway / "process.log").open("w", buffering=1) as log:
            with subprocess.Popen(
                args + ["--rm", image, "python", "-m", "kaggle_evaluation.gga_gateway"],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
            ) as child:
                for line in child.stdout:
                    log.write(line)
                    if (
                        line.startswith("[GGA] Game ")
                        or "Game time" in line
                        or "Evaluation complete" in line
                    ):
                        print(line.rstrip(), flush=True)
                code = child.wait()
        launch.update(wall_s=round(time.monotonic() - start, 3), exit_code=code)
        save(root / "launch.json", launch)
        if code:
            raise RuntimeError(f"Stock gateway exited {code}")
    finally:
        log_container(name, server / "process.log")
        subprocess.run(
            ["docker", "rm", "--force", name], check=True, stdout=subprocess.DEVNULL
        )
    assert json.loads((gateway / "result.json").read_bytes()) == {"Succeeded": True}
    assert not (server / "submission.parquet").exists()
    proof = root / "proof"
    retain(
        raw, root / "sdcp-contest.ipynb", root / "kit", Path(__file__).resolve(), proof
    )
    # The shared retention utility uses the original launcher's filename for this field.
    kit = json.loads((proof / "kit.json").read_bytes())
    kit["hosted_runner.py"] = kit.pop("rehearse.py")
    kit["cell_runner_sha256"] = sha256(CELL_RUNNER.read_bytes()).hexdigest()
    save(proof / "kit.json", kit)
    for filename in ("stage.json", "machine.json", "launch.json"):
        shutil.copy2(root / filename, proof / filename)
    binaries = {}
    for helper in sorted(server.glob("*.so")):
        data = helper.read_bytes()
        assert data[:6] == b"\x7fELF\x02\x01"
        binaries[helper.name] = {
            "machine": int.from_bytes(data[18:20], "little"),
            "sha256": sha256(data).hexdigest(),
        }
    save(proof / "helpers.json", binaries)
    for role in ("save-competition", "save-dataset"):
        shutil.copy2(raw / role / "process.log", proof / role / "process.log")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("image")
    args = cli.parse_args()
    play(args.root.resolve(), args.image)
