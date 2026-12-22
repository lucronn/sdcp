# Checking the second-player release on four ten-minute games

The last notebook tested for the full schedule finished Off Line and Cavebots. The maze reached 8:28 and the asteroid game reached 9:28. The intervening round-continuation release has a short-game result only. The first full attempt for the downloaded second-player release is [registered on issue 94](https://github.com/lucronn/sdcp/issues/94#issuecomment-7961436621).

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
