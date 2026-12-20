"""Record a running contest worker, its actual software volume and the SDCP gate receipts."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def capture(worker, software, unit, evidence):
    pid = int(
        subprocess.check_output(["systemctl", "show", unit, "-p", "MainPID", "--value"])
    )
    proc = Path("/proc") / str(pid)
    args = (proc / "cmdline").read_bytes().decode().rstrip("\0").split("\0")
    assert (
        Path(args[0]).name == "qemu-system-x86_64"
        and (proc / "cwd").resolve() == worker.resolve()
    )
    names = ("-name", "-accel", "-machine", "-m", "-smp", "-nic")
    options = {key: args[args.index(key) + 1] for key in names}
    assert options == {
        "-name": "sdcp-contest-worker",
        "-accel": "kvm",
        "-machine": "q35",
        "-m": "1536",
        "-smp": "4",
        "-nic": "none",
    }
    group = (proc / "cgroup").read_text().strip().split("::")[1]
    assert group.startswith("/user.slice/user-997.slice/")
    current = worker / "runtime.sqfs"
    assert current.samefile(software)
    opened = set()
    for fd in (proc / "fd").iterdir():
        try:
            if fd.samefile(current):
                opened.add(fd.name)
        except FileNotFoundError:
            continue
    assert opened, "The running QEMU does not have the specified software volume open"
    gates = {}
    for number in range(1, 7):
        path = evidence / f"phase{number}-latest.json"
        row = json.loads(path.read_bytes())
        assert row["phase"] == number and row["exit_code"] == 0
        assert (row["profile"]["accelerator"], row["profile"]["graphics"]) == (
            "kvm",
            "virtio-2d",
        )
        for earlier in row["prerequisites"]:
            assert (
                digest(evidence / f"phase{earlier['phase']}-latest.json")
                == earlier["manifest_sha256"]
            )
        gates[f"tests/verify_phase_{number}.sh"] = dict(
            exit_code=0, manifest=digest(path)
        )
    limits = Path("/sys/fs/cgroup/user.slice/user-997.slice")
    files = {
        p.name: digest(p) for p in sorted((worker / "input").iterdir()) if p.is_file()
    }
    return dict(
        qemu=options,
        group=group,
        input_files=files,
        gates=gates,
        shared_software_file=True,
        qemu_has_software_open=True,
        launcher_sha256=digest(worker / "launch.sh"),
        software_bytes=current.stat().st_size,
        soft_limit=(limits / "memory.high").read_text().strip(),
        hard_limit=(limits / "memory.max").read_text().strip(),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("worker", type=Path)
    parser.add_argument("software", type=Path)
    parser.add_argument("unit")
    parser.add_argument("evidence", type=Path)
    print(json.dumps(capture(**vars(parser.parse_args())), indent=2))
