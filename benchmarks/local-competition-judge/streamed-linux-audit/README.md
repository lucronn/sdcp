# Stream numbered Kaggle archives during Linux regrading

The Linux regrade worker expands the compressed archive directly from its SSH input and hashes the entire stream, including the trailing bytes. The referee starts after the archive, source files, notebook and report match their saved fingerprints. The collecting host retains its downloaded archive.

| Numbered rehearsal | Original scratch | Streamed scratch | Reduction | Matching panel files | Acknowledged inputs |
|---|---:|---:|---:|---:|---:|
| lucron/sdcp-judge-imports-v4/1 | 134,418,432 bytes | 79,572,992 bytes | 40.8% | 1,009 | 4,758 |
| lucron/sdcp-judge-full-v5-1393c021ecbd/1 | 167,030,784 bytes | 104,534,016 bytes | 37.4% | 1,036 | 47,564 |

Measurements count allocated filesystem blocks in the worker's temporary directory immediately before it launches the released camera referee. The ordinary and streamed runs returned identical complete Linux receipts and file manifests for both numbered saves. [V5 full-clock measurement](ubuntu-v5.json) · [V4 measurement](ubuntu-v4.json)

## Reproduce on Ubuntu

Run from the SDCP source checkout with the collected numbered save, SSH access to the judge, its Python environment and the released organizer kit.

```sh
benchmark=../sdcp-progress/benchmarks/local-competition-judge/streamed-linux-audit
rtk proxy python3 -B "$benchmark/measure.py" /path/to/collected-case \
  "$benchmark/before.py" "$benchmark/audit_on_linux.py" /tmp/regrade-allocation.json \
  --host judge-host --python /path/to/judge-venv/bin/python --kit /path/to/organizer-kit
```

The measurement sends the same verified archive to each worker. It checks the complete regrade, the SHA-256 of every materialized panel file and the observed block saving before writing the result. [Measurement script](measure.py) · [Streamed Linux worker](audit_on_linux.py)
