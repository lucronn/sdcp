"""Package the terminal worker records without carrying its writable disks."""

import argparse
import gzip
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import tarfile


def service_receipt(name, boot_id, captured_us):
    data = subprocess.check_output(
        ["journalctl", "-b", boot_id, "-u", name, "-o", "json", "--no-pager"], text=True
    )
    events = [json.loads(line) for line in data.splitlines()]
    rows = [
        dict(
            message=r["MESSAGE"],
            message_id=r.get("MESSAGE_ID"),
            invocation=r["INVOCATION_ID"],
            realtime_us=int(r["__REALTIME_TIMESTAMP"]),
        )
        for r in events
        if r.get("UNIT") == name and r.get("INVOCATION_ID")
    ]
    starts = [
        r
        for r in rows
        if r["message_id"] == "39f53479d3a045ac8e11786248231fbf"
        and r["realtime_us"] <= captured_us
    ]
    assert starts, "no running invocation preceded the observed machine"
    invocation = max(starts, key=lambda r: r["realtime_us"])["invocation"]
    last = [r for r in rows if r["invocation"] == invocation]
    success = any(
        r["message_id"] == "7ad2d189f7e94e70a38c781354912448"
        and r["message"] == name + ": Deactivated successfully."
        for r in last
    )
    return dict(success=success, events=last)


def pack(base, mode, destination):
    folder = base / mode
    out = folder / "output"
    unit = f"sdcp-contest-io-{mode}-20261220.service"
    watcher = f"sdcp-contest-io-watch-{mode}-20261220.service"
    for name in (unit, watcher):
        assert (
            subprocess.run(["systemctl", "is-active", "--quiet", name]).returncode != 0
        )
    boot_id = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    captured_us = (out / "machine.json").stat().st_mtime_ns // 1000
    worker, observer = (
        service_receipt(name, boot_id.replace("-", ""), captured_us)
        for name in (unit, watcher)
    )
    sources = {
        n: sha256((base / n).read_bytes()).hexdigest()
        for n in ("prepare.py", "observe.py", "capture_machine.py", "unit_memory.py")
    }
    services = ["sdcp-desktop-vm", "sdcp-desktop-web"]
    traces = ["devices", "unit-memory"]
    if mode == "cached":
        traces.append("cache-pages")
        sources["observe_cache.py"] = sha256(
            (base / "observe_cache.py").read_bytes()
        ).hexdigest()
    terminal = dict(
        worker_exit=int((out / "worker-exit.txt").read_text()),
        qemu_success=worker["success"],
        observer_success=observer["success"],
        desktop_active=all(
            subprocess.run(["systemctl", "is-active", "--quiet", n]).returncode == 0
            for n in services
        ),
        host_boot_id=boot_id,
        collector_files=sources,
        journal={"qemu": worker, "observer": observer},
    )
    with tarfile.open(destination, "x:gz") as tape:

        def add(name, raw):
            item = tarfile.TarInfo(mode + "-" + name)
            item.size = len(raw)
            tape.addfile(item, BytesIO(raw))

        for src, dest in (
            ("memory-long.tar.xz", "stock.tar.xz"),
            ("machine.json", "machine.json"),
        ):
            add(dest, (out / src).read_bytes())
        for name in traces:
            add(
                name + ".jsonl.gz",
                gzip.compress((out / (name + ".jsonl")).read_bytes(), mtime=0),
            )
        add("exit.json", (json.dumps(terminal, indent=2) + "\n").encode())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("mode", choices=("direct", "cached"))
    parser.add_argument("destination", type=Path)
    pack(**vars(parser.parse_args()))
