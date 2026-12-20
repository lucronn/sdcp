"""Read only memory and crash messages from a shut-down contest worker's journal."""

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory


def read(*args):
    return subprocess.check_output(list(map(str, args)), text=True)


def inspect(worker, receipt="stock.tar.gz"):
    overlay = worker / "boot.qcow2"
    if Path(receipt).name != receipt:
        raise ValueError("Expected a filename in the worker output directory")
    stock = worker / "output" / receipt
    assert (worker / "output" / "worker-exit.txt").read_text().strip() == "0" and stock.is_file()
    if shutil.disk_usage(worker).free < 4 * 1024**3:
        raise ValueError("Need space for a disposable read-only inspection copy")
    info = json.loads(read("qemu-img", "info", "--output=json", overlay))
    assert info["format"] == "qcow2" and not info["dirty-flag"]
    out = {"stock_archive": sha256(stock.read_bytes()).hexdigest(),
           "stock_mtime_utc": datetime.fromtimestamp(stock.stat().st_mtime, timezone.utc).isoformat(),
           "overlay_bytes": overlay.stat().st_size, "events": []}
    with TemporaryDirectory(dir=worker) as tmp:
        folder = Path(tmp)
        raw = folder / "inspection.raw"
        subprocess.run(["qemu-img", "convert", "-f", "qcow2", "-O", "raw", overlay, raw], check=True)
        table = json.loads(read("sfdisk", "-J", raw))["partitiontable"]
        part = max(table["partitions"], key=lambda part: part["size"])
        device = read("losetup", "--find", "--show", "--read-only", "--offset",
                      part["start"] * table["sectorsize"], "--sizelimit",
                      part["size"] * table["sectorsize"], raw).strip()
        try:
            journals = folder / "recovered"
            journals.mkdir()
            trace = subprocess.run(["debugfs", "-R", f"rdump /var/log/journal {journals}", device],
                                   capture_output=True, text=True, check=True)
            if "File not found" in trace.stderr:
                out["journal_status"] = "no persistent journal directory"
                return out
        finally:
            subprocess.run(["losetup", "-d", device], check=True)
        journal_files = sorted(journals.rglob("*.journal"))
        if not journal_files:
            out["journal_status"] = "no persistent journal files"
            return out
        locations = {p.parent for p in journal_files}
        assert len(locations) == 1
        args = ["journalctl", "--no-pager", "--directory", str(locations.pop())]
        boots = json.loads(read(*args, "--list-boots", "--output=json"))
        out["journal_status"] = "recovered"
        out["boot"] = boots[-1]
        pattern = re.compile(r"Out[ -]of[ -]memory|oom-kill|oom_reaper|Killed process|Memory pressure|"
                             r"segfault|dumped core|core dumped|hung task|blocked for more than|"
                             r"page allocation failure|GPU HANG", re.I)
        entries = read(*args, "--boot=0", "--output=json").splitlines()
        out["entries"] = len(entries)
        out["kernel_entries"] = 0
        for line in entries:
            data = json.loads(line)
            out["kernel_entries"] += data.get("_TRANSPORT") == "kernel"
            msg = data.get("MESSAGE")
            if isinstance(msg, str) and pattern.search(msg):
                out["events"].append({"utc_us": int(data["__REALTIME_TIMESTAMP"]),
                                      "boot_us": int(data["__MONOTONIC_TIMESTAMP"]),
                                      "source": data.get("SYSLOG_IDENTIFIER"), "message": msg})
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("worker", type=Path)
    parser.add_argument("--receipt", default="stock.tar.gz", help="Completed organizer archive in worker/output")
    args = parser.parse_args()
    print(json.dumps(inspect(args.worker.resolve(), args.receipt), indent=2))
