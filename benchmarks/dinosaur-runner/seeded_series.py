"""Run the independent course in the registered order with the normal practice harness."""

import json
import runpy
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
from zlib import crc32

SHORT_SALT = "sdcp-dinosaur-dec23-first-independent"
LANDING_SALT = "sdcp-dinosaur-dec24-landing-reserve"


def series(project, study, play, packer, evidence, host, variant):
    if host not in ("mac", "linux") or variant not in ("candidate", "landing"):
        raise ValueError("Unknown host or variant")
    books = {
        "installed": project / "runs/verified-notebooks/current.ipynb",
        variant: study / (variant + ".ipynb"),
    }
    order = ("installed", variant) if host == "mac" else (variant, "installed")
    jobs = [("fresh-" + role, role, "2026-12-23", "1", SHORT_SALT) for role in order]
    if variant == "landing":
        jobs = [
            (
                "landing-reserve-installed"
                if role == "installed"
                else "landing-reserve",
                role,
                "2026-12-24",
                "1",
                LANDING_SALT,
            )
            for role in order
        ]
        jobs.append(("landing-original", variant, "2026-12-21", "0.5", None))
    pack = runpy.run_path(str(packer))["pack"]
    for name, role, day, minutes, salt in jobs:
        identity = "protocol" if role == "installed" else role
        expected = json.loads((study / (identity + ".json")).read_bytes())["notebook"]
        assert sha256(books[role].read_bytes()).hexdigest() == expected
        case = host + "-" + name
        target = study / case
        assert not target.exists()
        cmd = [
            sys.executable,
            play,
            project,
            study / "kit",
            books[role],
            target,
            "field-a",
            "--day",
            day,
            "--minutes",
            minutes,
        ]
        if salt:
            cmd.extend(["--seed-salt", salt])
        with (study / (case + ".log")).open("x") as log:
            subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT, check=True)
        receipt = json.loads((target / "practice.json").read_bytes())
        assert receipt.get("practice_seed_salt") == salt
        expected_seed = crc32((salt + ":field-a").encode()) if salt else 3510301554
        assert receipt["seed"] == expected_seed
        pack(
            target,
            evidence / (case + ".tar.xz"),
            extra_files=["notebook/listening.json", "notebook/server.log"],
        )
        print(case, flush=True)


if __name__ == "__main__":
    series(*map(Path, sys.argv[1:6]), *sys.argv[6:])
