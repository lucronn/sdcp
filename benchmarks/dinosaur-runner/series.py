"""Play the four registered comparisons in fresh ordinary notebook processes."""

import json
import runpy
import subprocess
import sys
from hashlib import sha256
from pathlib import Path


def series(project, study, kit, play, pack_path, evidence, host):
    root = Path(__file__).resolve().parent
    policy = {
        "installed": project / "runs/verified-notebooks/current.ipynb",
        "candidate": study / "candidate.ipynb",
    }
    expected = {
        role: json.loads((root / filename).read_bytes())["notebook"]
        for role, filename in (
            ("installed", "protocol.json"),
            ("candidate", "candidate.json"),
        )
    }
    order = ["installed", "candidate"] if host == "mac" else ["candidate", "installed"]
    jobs = [("repair", "candidate", "2026-12-22", "2")]
    jobs += [("reserve-" + role, role, "2026-12-23", "1") for role in order]
    jobs.append(("original-candidate", "candidate", "2026-12-21", "0.5"))
    pack = runpy.run_path(str(pack_path))["pack"]
    evidence.mkdir(exist_ok=True)
    for name, role, day, minutes in jobs:
        label = host + "-" + name
        target = study / label
        assert (
            not target.exists()
            and sha256(policy[role].read_bytes()).hexdigest() == expected[role]
        )
        with (study / (label + ".log")).open("x") as output:
            subprocess.run(
                [
                    sys.executable,
                    play,
                    project,
                    kit,
                    policy[role],
                    target,
                    "field-a",
                    "--day",
                    day,
                    "--minutes",
                    minutes,
                ],
                stdout=output,
                stderr=subprocess.STDOUT,
                check=True,
            )
        pack(
            target,
            evidence / (label + ".tar.xz"),
            extra_files=["notebook/listening.json", "notebook/server.log"],
        )
        print(label, flush=True)


if __name__ == "__main__":
    series(*map(Path, sys.argv[1:7]), sys.argv[7])
