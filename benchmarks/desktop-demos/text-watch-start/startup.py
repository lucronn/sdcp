"""Time fresh native model initialization from process launch to its ready byte."""
import argparse
import json
from pathlib import Path
import socket
from statistics import median
import subprocess
import sys
from time import perf_counter_ns


def time_start(command, checkout):
    parent, child = socket.socketpair()
    with parent, child:
        args = [sys.executable, *command, str(child.fileno())]
        start = perf_counter_ns()
        with subprocess.Popen(args, pass_fds=(child.fileno(),), cwd=checkout) as job:
            child.close()
            try:
                parent.settimeout(5)
                assert parent.recv(1) == b'1'
                ready = perf_counter_ns()
            finally:
                parent.close()
            assert job.wait(timeout=5) == 0
    return (ready-start)/1e6


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('earlier_checkout', type=Path)
    cli.add_argument('output', type=Path)
    args = cli.parse_args()
    worker = Path(__file__).resolve().with_name('ocr_worker.py')
    commands = dict(stock=['-c', 'from deploy.vps.text_readback import serve_ocr; import sys; serve_ocr(int(sys.argv[1]))'],
                    worker=['-S', str(worker)])
    rows = []
    for i in range(10):
        row = {}
        for mode in (('stock','worker') if i%2==0 else ('worker','stock')):
            row[mode] = time_start(commands[mode], args.earlier_checkout)
        rows.append(row)
    args.output.write_text(json.dumps(dict(rows=rows,median={k:median(r[k] for r in rows) for k in commands}),indent=2)+'\n')
