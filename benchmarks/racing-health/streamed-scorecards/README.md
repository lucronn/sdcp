# Checking 38 races without unpacking 91,795 files

The race score checker used to unpack both drivers’ recordings to find 33 finishes. It now reads the original turn logs, opens only the referenced pictures and checks the printed scores. On the same 19 roads, the check went from **33.7 to 2.45 seconds on Mac** and **9.09 to 3.87 seconds on Ubuntu**. [Mac timings](mac.json) · [Ubuntu timings](ubuntu.json)

The largest extracted race took **40.3 MB** on disk. The new reader wrote **zero temporary files**. Across 60 races from two studies it reproduced all 63 score appearances, their frame numbers and both score sheets pixel for pixel. [Original score sheet](../one-extra-detour-tick/scorecards.png) · [Compared output hashes](reconstructed.json) · [Native Ubuntu check](https://github.com/lucronn/sdcp/actions/runs/51507976306)

The three paired measurements alternated which collector ran first. They include checking each compressed archive, reading the pictures and constructing the sheet. The timing starts after imports and excludes downloading the inputs. A separate run counted writable file opens and inspected the old extraction before cleanup, counting hard links once. The 91,795 paths are cumulative across 19 sequential extractions. Peak allocated storage counts file blocks. The compressed originals and final requested output files are separate from that temporary space.

The faster reader still decompresses the tar stream to find its journals and original pictures. It resolves the exact file for each participant, including a link into the other participant's recording. It verifies the picture bytes against the decision journal before reading the same 190×35 pixels as the extracted reader. A racing-to-menu transition supplies a printed score even when the same picture appears on multiple lives. [Reader](../one-more-outward-tick/archived_cards.py) · [Compatibility tests](../one-more-outward-tick/test_archived_cards.py)

## Reproduce

From the repository root, use Python 3.12, Pillow 13.0.0, Polars 2.2.0, zstd and a Git checkout containing commit `9732d2e6`. The comparison runs the collector from that revision in a fresh process for each baseline measurement. Substitute the directory containing the release archives for `/tmp/race-scores`.

```sh
gh release download racing-one-extra-detour-tick -R lucronn/sdcp -p '*.tar.zst' --dir /tmp/race-scores
python benchmarks/racing-health/streamed-scorecards/check_output.py /tmp/race-scores benchmarks/racing-health/one-extra-detour-tick
python benchmarks/racing-health/streamed-scorecards/compare.py /tmp/race-scores
```

The native workflow also repeats both CLI modes on the older eleven-road study. [Archived Ubuntu runs](https://github.com/lucronn/sdcp/releases/tag/racing-one-extra-detour-tick) · [Earlier recordings](https://github.com/lucronn/sdcp/releases/tag/racing-shallow-escape)
