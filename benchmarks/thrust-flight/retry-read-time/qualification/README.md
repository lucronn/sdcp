# Three courses on the game clock

Looking for the retry prompt took less time in a test on saved pictures. Here the organizer timed the whole reply while the pilot was flying. I ran the released notebook and the trial separately on the same September, November and December practice courses. Each game lasted 45 seconds and asked for a decision every 200 ms. [Registered test](https://github.com/lucronn/sdcp/issues/121) · [Earlier retry timing](../)

Across 672 decisions per notebook, 95% of replies reached the organizer within **19.23 ms** with the trial reader, compared with **21.07 ms** with the release. The trial answered faster on all three courses. That cut the pooled 95th-percentile reply time by 8.7%. [Watch the 15-second comparison](three-courses.mp4) · [See December’s clocks](three-courses.mp4#t=10)

| Course | Released p95 | Trial p95 | Matched controls | Matched pictures |
| --- | ---: | ---: | ---: | ---: |
| September | 21.08 ms | 19.30 ms | 224 | 896 |
| November | 21.04 ms | 19.10 ms | 224 | 896 |
| December | 20.84 ms | 19.10 ms | 224 | 896 |
| **Pooled** | **21.07 ms** | **19.23 ms** | **672** | **2,688** |

The pilots made the same 672 decisions and produced the same 2,688 camera frames. The packaged notebook repeated October’s five gates, crash, restart and extra gate. On the four stock games, all 596 decisions, their camera frames and the four final scores matched the release. Both notebooks cleared eight gates on each of the three courses. [Original times and photographed passages](results.json) · [Notebook selection](selection.json)

After the games I replayed the trial’s decisions to identify the turns that actually checked the prompt. The reader ran on 324 of the 672 first-life decisions. For those turns the organizer’s recorded p95 was 21.61 ms with the release and 20.08 ms with the trial. For the other 348 turns the times were 7.19 and 7.02 ms. [Which frames included a check](prompt-turns.json)

[Download the selected notebook](https://github.com/lucronn/sdcp/releases/download/full-frame-flight-reader/sdcp-contest.ipynb) · [Source and release notes](https://github.com/lucronn/sdcp/releases/tag/full-frame-flight-reader)

## Reproduce the results

From the repository root, run the following command with Python 3.12, Pillow 13.0.0, NumPy 2.5.5, Polars 2.2.0, a C compiler, libjpeg development headers, patch and zstd.

```sh
python benchmarks/thrust-flight/retry-read-time/qualification/verify_qualification.py /tmp/sdcp-full-frame-qualification
```

The verifier rebuilds the candidate from the released source and checks its exact notebook digest. It compares ordered connected-component boxes on 20 full-size masks. It reconstructs the seven fresh flight records with the original JPEGs, checks every receipt, reads the pictured passages, and calculates the timing thresholds from the organizer’s clocks. It reads the four stock scorecards from their original game records. [Package identity](package.json) · [Mask checks](masks.json) · [540 packaged source tests](packaged-tests.txt) · [540 installed source tests](installed-tests.txt) · [Compact flight records](flight-receipts.zip) · [Stock game records](stock/)

For a new live run, stage the public organizer kit and flight fixture, then run the existing flight recorder with the course date and seed salt. For example, the September trial used the following arguments. Run each notebook in a fresh output directory and follow the registered course order. [Flight setup](../../README.md) · [Course descriptions, dates and salts](../../retry-keys/qualification/protocol.json)

```sh
python benchmarks/unfamiliar-paddle/play.py /path/to/practice-source /path/to/kit-A trial.ipynb A-candidate flight --minutes .75 --day 2026-09-06 --seed-salt thrust-flight-six
```
