# Jump to a verified contest picture

At 3:36 in the four-minute November 17 maze, the original command had to decompress 503.6 MB of archived JPEG data before it could show the requested picture. The new command reads the ledger, a 289-byte seek table and one 3.2 MB compressed block. It checks the picture against its original SHA-256 before writing it. [Watch the lookup at 1/6 speed](https://lucronn.github.io/sdcp/#replay-b8f00f62a5020021) · [Exact byte ranges](mac-ranges.json)

| Requested picture | Mac command | Ubuntu command | Camera size on Mac |
| --- | ---: | ---: | ---: |
| 90 s of 100 s | 143 → 44 ms | 279 → 49 ms | 52.5 → 50.2 MB |
| 180 s of 200 s | 238 → 45 ms | 552 → 55 ms | 102.9 → 98.9 MB |
| 216 s of 240 s | 277 → 48 ms | 613 → 57 ms | 133.8 → 126.8 MB |

Times are wall-clock medians of four fresh command processes per format after a warm-up. Each command located the requested organizer frame, checked its JPEG against the original ledger and wrote the image. The measurement script then checked the output independently. The 100- and 200-second recordings came from earlier Mac games. The four-minute camera came from a separate Ubuntu game and was held out while choosing the block size and compression level. The historical decoder recovered all 2,697 original JPEGs on each machine. [Mac samples](mac.json) · [Ubuntu samples](ubuntu.json) · [Earlier run before the final ledger validation](mac-initial.json) · [Earlier Ubuntu samples](ubuntu-initial.json)

The ordinary contest practice recorder now writes this format. It groups whole JPEGs into independent Zstandard frames of up to 16 MiB and adds a seek table at the end. A point lookup verifies the requested frame. The full audit checks every frame in order. The existing command also reads previously published recordings. In a fresh 30-second organizer game on each machine, the selected notebook supplied 149 matching decisions. Both recordings passed the full audit and yielded the final picture directly. [Mac game](mac-live.json) · [Ubuntu game](ubuntu-live.json) · [Verification](check.py) · [Default-recorder practice](ordinary-live.json)

The stronger compression takes more time when writing. On Mac, reading, checking and repacking the entire four-minute game took **0.79 s** with the original writer and **2.56 s** with the new writer. This is whole-archive wall time over four alternating pairs. [Write timings and sizes](pack-time-mac.json) · [Reproduce the write comparison](pack_time.py)

The first version grew the recordings by 26–29%. It also missed the 3× speed target on the shorter Mac run. Its first Ubuntu game recorded 149 pictures, then an import collision stopped the independent game audit. I kept that failed run and fixed the audit wrapper. The revised format uses stronger compression on smaller blocks. [First Mac measurements](first/mac.json) · [First Ubuntu measurements](first/ubuntu.json) · [Original run log](https://github.com/lucronn/sdcp/actions/runs/51937932606) · [First registration](registration.md) · [Follow-up criteria](second-comparison.md)

## Extract a picture

The [sample recording and ledger](https://github.com/lucronn/sdcp/releases/tag/contest-camera-seek) are from the fresh Ubuntu practice game. Download the two files into the same directory as `decisions.zst` and `turns.jsonl.gz`. From the repository root, run the frame command below. Frame 596 was the last delivered decision. [Sample sizes and checksums](demo-assets.json)

```sh
python3 benchmarks/maze-flower-approach/shared-arrow/ten-minutes/camera_stream.py ./camera 596 last.jpg
```

To reproduce the timing, run `python3 benchmarks/maze-flower-approach/shared-arrow/ten-minutes/seek/measure.py ASSETS NEW_WORK RESULTS_JSON` with Git, the GitHub CLI and Zstandard available. The script checks the pinned archives and uses the frozen previous reader from Git. The [Ubuntu workflow](../../../../../.github/workflows/contest-camera-seek.yml) also runs the fresh game and preserves its original evidence. [Zstandard seek table format](https://github.com/facebook/zstd/blob/dev/contrib/seekable_format/zstd_seekable_compression_format.md) · [Issue 262](https://github.com/lucronn/sdcp/issues/262)
