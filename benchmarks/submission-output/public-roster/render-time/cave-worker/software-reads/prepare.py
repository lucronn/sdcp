"""Build the two offline launchers from the published stock worker."""
import argparse
from pathlib import Path


def launcher(original, mode):
    if mode not in {"direct", "cached"}:
        raise ValueError(mode)
    disk = "readonly=on,cache=none,file=runtime.sqfs"
    monitor = "-monitor none -serial file:serial.log"
    if original.count(disk) != 1 or original.count(monitor) != 1:
        raise ValueError("Unexpected contest worker command")
    if mode == "cached":
        original = original.replace(disk, "readonly=on,cache=writeback,file=runtime.sqfs")
    return original.replace(monitor, "-qmp unix:observer.sock,server=on,wait=off " + monitor)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("mode", choices=("direct", "cached"))
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    with args.output.open("x") as stream:
        stream.write(launcher(args.source.read_text(), args.mode))
