# Checking the second-player release on four ten-minute games

The last notebook tested for the full schedule finished Off Line and Cavebots. The maze reached 8:28 and the asteroid game reached 9:28. The intervening round-continuation release has a short-game result only. The first full attempt for the downloaded second-player release is [registered on issue 94](https://github.com/lucronn/sdcp/issues/94#issuecomment-7961436621).

## First full result

The downloaded notebook completed **1 of 4** standard ten-minute games on six-core Debian. The organizer applied **9,914 of 11,996** scheduled replies. Off Line reached 600 seconds. Blarglike reached 304.3 seconds. Cavebots reached 600 seconds. Asteroid Capitalist reached 501.4 seconds.

| Game | Previous full run, game seconds | This run, game seconds | Frames of 12,000 | Replies of 2,999 |
| --- | ---: | ---: | ---: | ---: |
| Off Line | 600 | 600 | 11,999 | 2,958 |
| Blarglike | 508.05 | 304.3 | 6,069 | 1,452 |
| Cavebots | 600 | 600 | 12,000 | 2,999 |
| Asteroid Capitalist | 567.7 | 501.4 | 10,028 | 2,505 |

The organizer took 51 minutes and 50 seconds of real time. There were 110 unfilled decision slots before the games stopped and 1,972 scheduled afterward. The participant loaded 1 agent and logged 0 callback errors. Both save layouts wrote the expected placeholder. The public kit wrote four zero score rows and supplied no raw scores.

Blarglike had 12 complete sampled minutes. Chromium’s graphics process averaged 1.16–2.12 cores per minute and the contestant peaked at 6.8% of a core. Asteroid Capitalist had 13 complete sampled minutes. Chromium’s graphics process averaged 1.45–1.85 cores per minute and the contestant peaked at 1.8% of a core.

[Recomputed results](results.json) · [Original guest files](linux-originals.tar.gz) · [Current minute readings](minutes.json) · [Host power readings](power.jsonl)

The Mac also ran the Minesweeper package checks during Off Line. A low-priority source test began at 17:59:23 UTC and stopped at 18:00:04 because the package's native helpers had not been built. The normal helper setup ran at 18:00:09–18:00:14 and the prepared 605-test suite ran at 18:00:14–18:02:24. It passed. The guest's organizer, deadlines, test notebook and observer stayed fixed. The external power log includes the Mac's one-minute load samples. These are observed wall clocks on a shared host and do not isolate the effect of either contestant change.

After the maze had started, at approximately 18:06 UTC, the Mac began low-priority analysis of the separate Linux Minesweeper recordings, including a single-threaded short replay encode.

At 2026-12-22T18:11:05.615007+00:00 the Mac began the low-priority installed Minesweeper source check. The guest continued on the same organizer and notebook.

The local installed-source check ended at 2026-12-22T18:11:15.805005+00:00.

2026-12-22T18:19:56.721523+00:00 The host began the low-priority package rebuild, six native helpers and source tests for the next flag-count reader while the original stock guest was in Cavebots.

2026-12-22T18:20:06.354870+00:00 The flag-count package check ended.

2026-12-22T18:25:41.022886+00:00 The host began the low-priority package rebuild, six native helpers and source tests for the next flag-count reader while the original stock guest was in Cavebots.

2026-12-22T18:25:55.144227+00:00 The flag-count package check ended.

2026-12-22T18:29:25.639324+00:00 The host began single-threaded encoding of a 17.2-second Minesweeper comparison from the independent hosted camera files.

2026-12-22T18:35:46.623546+00:00 The host independently replayed five Minesweeper game pairs, compressed their public camera archive and measured seven low-priority pairs of short decision CPU recordings during the asteroid game. The game pairs themselves ran on separate hosted workers.

To verify the downloaded release from the public repository root, use Python 3.12.

```sh
board=benchmarks/three-in-a-row
study="$board/assigned-mark/stock-clock"
python -m pip install nbformat==5.10.4 polars==2.2.0
python benchmarks/four-color-memory/sequences/stock-clock/verify.py /path/to/sdcp-contest.ipynb --release "$board/assigned-mark" --study "$study" --parent-study "$board/stock-clock" --intermediate-release "$board/continued-rounds/grid-agreement"
python "$study/minutes.py" "$study" > /tmp/sdcp-release-minutes.json
diff "$study/minutes.json" /tmp/sdcp-release-minutes.json
```

## Where the previous run spent CPU time

Both games that stopped early have 13 complete wall-clock minutes in the external Linux samples. Chromium's graphics process used more than one CPU core in every measured minute. The contestant used at most 4.3% of one core in any of those minutes. Each range shows the smallest and largest minute average.

| Game | Chromium graphics, cores | Contestant, cores | Time with at least one runnable guest task waiting for CPU |
| --- | ---: | ---: | ---: |
| Blarglike | 1.47–1.68 | 0.025–0.043 | 3.9–9.0% |
| Asteroid Capitalist | 1.38–1.65 | 0.010–0.022 | 2.6–5.9% |

The clock starts at the first external observation of each game, including loading. Each pair of three-second samples belongs to the minute containing its midpoint. Each complete minute needs at least 57 seconds of samples, paired graphics and contestant sightings for at least 95% of that time, and no measured gap longer than ten seconds. The files retain partial minutes. Guest CPU pressure covers the whole guest. Attributing a frame delay to a particular process takes a separate controlled comparison. [Minute readings](previous-minutes.json) · [Original organizer and Linux samples](../../stock-clock/linux-originals.tar.gz) · [Matched maze playback](../../../maze-control-clock/)

Recompute the readings from the public repository root with Python 3.12.

```sh
board=benchmarks/three-in-a-row
analysis="$board/assigned-mark/stock-clock"
python "$analysis/minutes.py" "$board/stock-clock" > /tmp/sdcp-prior-minutes.json
diff "$analysis/previous-minutes.json" /tmp/sdcp-prior-minutes.json
```
