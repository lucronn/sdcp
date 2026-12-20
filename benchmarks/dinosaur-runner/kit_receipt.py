"""Bind the mounted game files and the organizer Python source used for the external run."""

import json
import platform
import sys
from hashlib import sha256
from pathlib import Path


def snapshot(kit, official, protocol):
    def sources(folder):
        return {
            p.relative_to(folder).as_posix(): sha256(p.read_bytes()).hexdigest()
            for name in ("gga", "kaggle_evaluation")
            for p in sorted((folder / name).rglob("*.py"))
        }

    files = {
        p.relative_to(kit / "assets/field").as_posix(): sha256(
            p.read_bytes()
        ).hexdigest()
        for p in (kit / "assets/field").rglob("*")
        if p.is_file()
    }
    assert files == json.loads(protocol.read_bytes())["files"]
    used, reference = sources(kit), sources(official)
    assert used == reference
    return {
        "host": platform.system(),
        "python": platform.python_version(),
        "machine": platform.machine(),
        "registry": json.loads((kit / "games.json").read_bytes()),
        "upstream": files,
        "sdk_source_count": len(used),
        "sdk_sha256": sha256(
            json.dumps(used, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest(),
    }


if __name__ == "__main__":
    print(json.dumps(snapshot(*map(Path, sys.argv[1:])), indent=2, sort_keys=True))
