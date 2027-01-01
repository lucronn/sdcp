# Share identical opening JPEGs in a collected judge panel

On Ubuntu ext4, the offline collector shared storage for 316 of the 952 opening JPEG paths in numbered rehearsal `lucron/sdcp-judge-full-v5-1393c021ecbd/1`. The extracted panel used **16,527,360 fewer allocated bytes**, a reduction of **16.0%**. Combining the panel and retained archive, allocation fell **10.0%**. [Ubuntu measurements](ubuntu-v5.json)

| Allocation | Ordinary extraction | Exact opening JPEG sharing |
|---|---:|---:|
| Opening JPEGs | 70,660,096 bytes | 54,132,736 bytes |
| Extracted panel | 103,120,896 bytes | 86,593,536 bytes |
| Extracted panel and retained archive | 165,617,664 bytes | 149,090,304 bytes |

All 1,036 file paths, lengths and SHA-256 fingerprints matched. Each tree reproduced the original native audit byte for byte across 16 games, 47,564 acknowledged inputs and 952 opening pictures. Both Asteroid Capitalist scoring rules yielded a practice interval of **0.522745–0.522849**. The compressed archive had the same SHA-256 before and after both extractions. [Checksums and score bounds](ubuntu-v5.json) · [Original full-clock audit](../full-clock-v5-ubuntu/ubuntu-audit.json)

## Reproduce the measurement

Use an SDCP source checkout with the collector change and a previously collected copy of the numbered rehearsal. The downloaded archive, staged notebook and verification receipt supply the measured inputs. The Ubuntu host needs the released organizer kit and the judge’s Python environment. Run the script from the SDCP source checkout.

```sh
benchmark=../sdcp-progress/benchmarks/local-competition-judge/collector-opening-storage
rtk proxy python3 -B "$benchmark/measure.py" \
  /path/to/collected-case /tmp/collector-storage-recheck.json \
  judge-host /path/to/judge-venv/bin/python /path/to/organizer-kit
```

The script stages both collector modes in temporary storage on the Ubuntu host, compares every materialized file and runs the released camera referee on both panels. It measures allocated bytes using `du` and retains the outcome as JSON. [Reproduction script](measure.py)

For an ordinary collection, append `--share-opening-pictures` to `collect_hosted_judge.py` when materializing a new panel. The archived helper checks each opening JPEG against the delivery ledger and hard-links only byte-identical files from the same game. The collector records the opening allocation in `hosted/opening-storage.json`. [Existing opening-storage design and tests](https://github.com/lucronn/sdcp/issues/56)
