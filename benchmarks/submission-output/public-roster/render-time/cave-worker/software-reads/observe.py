"""Observe virtual disks and the stock organizer from outside the offline worker."""
import argparse
import json
import os
from pathlib import Path
import socket
import sys
import time

from capture_machine import capture


class Monitor:
    def __init__(self, path):
        self.socket = socket.socket(socket.AF_UNIX)
        self.socket.settimeout(6)
        self.socket.connect(str(path))
        self.stream = self.socket.makefile("rb")
        self.version = json.loads(self.stream.readline())["QMP"]["version"]["qemu"]
        self.query("qmp_capabilities")

    def query(self, name):
        self.socket.sendall((json.dumps({"execute": name}) + "\n").encode())
        while line := self.stream.readline():
            reply = json.loads(line)
            if "error" in reply:
                raise RuntimeError(reply["error"])
            if "return" in reply:
                return reply["return"]
        raise EOFError("QEMU closed the observation socket")

    def close(self):
        self.stream.close()
        self.socket.close()


def observe(folder, software, unit, evidence, mode):
    import subprocess
    identity = capture(folder, software, unit, evidence)
    pid = subprocess.check_output(["systemctl", "show", "-p", "MainPID", "--value", unit], text=True).strip()
    proc = Path("/proc") / pid
    files = []
    for fd in (proc / "fd").iterdir():
        try:
            if fd.samefile(software):
                flags = (proc / "fdinfo" / fd.name).read_text().split("flags:")[1].split()[0]
                files.append(int(flags, 8))
        except FileNotFoundError:
            continue
    assert files and all((f & os.O_ACCMODE) == os.O_RDONLY for f in files)
    assert all(bool(f & os.O_DIRECT) == (mode == "direct") for f in files)
    # Use a relative address to fit the Unix socket length limit.
    os.chdir(folder)
    monitor = Monitor("observer.sock")
    output = folder / "output"
    command = "memory-long"
    log = output / (command + "-live.log")
    done = output / "worker-exit.txt"
    fields = ("rd_bytes", "wr_bytes", "rd_operations", "wr_operations", "rd_total_time_ns", "wr_total_time_ns")
    try:
        devices = {}
        for dev in monitor.query("query-block"):
            if disk := dev.get("inserted"):
                devices[dev["device"]] = dict(file=Path(disk["file"]).name, read_only=disk["ro"],
                                              cache_direct=disk["cache"]["direct"])
        assert devices["software"] == dict(file="runtime.sqfs", read_only=True, cache_direct=mode=="direct")
        identity.update(software_descriptor_flags=files, devices=devices, qemu_version=monitor.version)
        (output / "machine.json").write_text(json.dumps(identity, indent=2) + "\n")
        with (output / "devices.jsonl").open("x", buffering=1) as stream:
            while True:
                text = log.read_text(errors="replace") if log.exists() else ""
                counters = {d["device"]: {k:d["stats"][k] for k in fields}
                            for d in monitor.query("query-blockstats") if d["device"] in devices}
                assert set(counters) == set(devices)
                io = {k.strip(":"):int(v) for k,v in (l.split() for l in (proc / "io").read_text().splitlines())}
                row = dict(host_ns=time.monotonic_ns(), devices=counters, host_process_read_bytes=io["read_bytes"],
                           game_started="[GGA] Game 1/1:" in text,
                           relaunches=text.count(": the browser crashed and was relaunched;"),
                           evaluation_complete="[GGA Gateway] Evaluation complete" in text,
                           worker_exit=done.read_text().strip() if done.exists() else None)
                print(json.dumps(row, separators=(",",":")), file=stream)
                if row["worker_exit"] is not None:
                    return
                time.sleep(1)
    finally:
        monitor.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("software", type=Path)
    parser.add_argument("unit")
    parser.add_argument("evidence", type=Path)
    parser.add_argument("mode", choices=("direct", "cached"))
    observe(**vars(parser.parse_args()))
