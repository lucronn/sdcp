# Reading the same lanes with less CPU

The player recognizes frogs, logs and cars by comparing their rendered colors with colors it learned from the opening pictures. The earlier reader built an array of three differences for every pixel in each lane, then reduced it to the largest difference. The revision computes that same maximum directly from the red, green and blue channels. Both readers keep the original color thresholds, including colors that sit exactly on the boundary. [Code change and boundary test](reader.patch)

| Recorded 90-second game | CPU for 449 decisions, earlier | Revised | CPU saved | 95th-percentile decision, earlier → revised |
| --- | ---: | ---: | ---: | ---: |
| March | 7.23 s | 5.41 s | 25.1% | 27.6 → 20.3 ms |
| May | 7.37 s | 4.39 s | 40.4% | 25.2 → 16.2 ms |
| June | 7.59 s | 5.09 s | 32.9% | 30.6 → 19.8 ms |

Both notebooks returned all **1,347 original decisions**. On **2,694 pictures**, including 214 where neither reader could locate the frog, both produced the same board reading. The comparison checked the position, open bays, lane masks and visibility masks. The source suite passed 642 tests. [All timing samples](timing.json) · [Picture comparisons](pictures.json) · [Original games](https://github.com/lucronn/sdcp/releases/download/moving-lanes-evidence/river-edges-90s.tar.zst)

I measured CPU time on the calling thread inside the complete participant decision. Each result is the median of five runs per notebook on an Apple M4. Each pair used fresh Python processes and the order alternated between pairs. The ordinary headless practice organizer was also running on the Mac. The acceptance target was at least 15% less CPU on each course, with at most a 5% increase in the 95th percentile. The game camera still ran at its original cadence. [Registered thresholds](https://github.com/lucronn/sdcp/issues/143#issuecomment-7966538933) · [Measurement code](measure.py)

Extract the original games, build the [river-edge source](../river-edges/) and copy it into a second directory. Apply `reader.patch` in the copy using `patch -p1`. Both resulting notebooks must match the [frozen digests](builds.json). Use Python 3.12, NumPy, Pillow and the organizer kit used for the original games.

```sh
python boards.py /path/to/earlier /path/to/revised /path/to/games
python measure.py /path/to/earlier /path/to/kit /path/to/games --candidate /path/to/revised
```
