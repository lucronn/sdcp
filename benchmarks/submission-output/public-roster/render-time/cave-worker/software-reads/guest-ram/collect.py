"""Copy the finished contest worker's evidence without its writable virtual disks."""
import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess


def collect(base, memory_mib, dest):
    output = base / str(memory_mib) / "output"
    unit = f"sdcp-contest-cave-ram{memory_mib}-20261220-game.service"
    if subprocess.run(["systemctl", "is-active", "--quiet", unit]).returncode == 0:
        raise RuntimeError(f"{unit} is still running")
    dest.mkdir()
    interrupted = (output / "operator-stop.json").is_file()
    names = ["machine.json", "worker.log", "observer-exits.txt", "desktop-status.txt",
             "boot-id.txt", "kernel.txt", "device-watch.log", "memory-watch.log"]
    if interrupted:
        names.extend(["operator-stop.json", "desktop-health-during-game.json",
                      "desktop-health-after-stop.json", "recovery.json", "memory-long-live.log"])
        assert not (output / "worker-exit.txt").exists() and not (output / "memory-long.tar.xz").exists()
        shutil.copytree(output / "partial-saves",dest / "partial-saves")
    else:
        names.extend(["memory-long.tar.xz", "worker-exit.txt"])
    for name in names:
        shutil.copyfile(output / name, dest / name)
    for name in ("devices", "unit-memory"):
        raw = (output / (name + ".jsonl")).read_bytes()
        (dest / (name + ".jsonl.gz")).write_bytes(gzip.compress(raw, mtime=0))
    events = []
    for line in (output / "unit-journal.jsonl").read_bytes().splitlines():
        row = json.loads(line)
        if row.get("UNIT") == unit and row.get("INVOCATION_ID"):
            events.append(dict(message=row["MESSAGE"], message_id=row.get("MESSAGE_ID"),
                               invocation=row["INVOCATION_ID"], realtime_us=int(row["__REALTIME_TIMESTAMP"])))
    observers = ("unit_memory.py", "observe.py", "capture_machine.py", "series.sh")
    sources = {name: sha256((base / name).read_bytes()).hexdigest() for name in observers}
    terminal = dict(host_boot_id=Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
                    events=events, source_sha256=sources)
    (dest / "host.json").write_text(json.dumps(terminal,indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base",type=Path)
    parser.add_argument("memory_mib",type=int,choices=(1536,2560))
    parser.add_argument("dest",type=Path)
    collect(**vars(parser.parse_args()))
