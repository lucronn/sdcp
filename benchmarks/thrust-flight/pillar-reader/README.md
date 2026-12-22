# When the pilot tracked a pillar

In one October picture the plane and the short pillar below it were both in view. The released reader picked the larger shape. Its estimate was **127.5 pixels** from the plane on the original 800 × 600 screen. The trial recognized the two aligned sections of the gate and found the plane within **2.5 pixels**. Both readers saw the same JPEG. [Watch the comparison](tracking-the-plane.mp4) · [Pause on the boxes](tracking-the-plane.mp4#t=3)

## Reading the saved flights

I replayed the two readers on all 896 decision pictures from four previous practice flights. A separate referee located the blue fuselage on 869. The released reader was more than 30 pixels off in 21 pictures and gave no position in three others. The trial found the plane on all 869. Its largest error on either axis was 5.25 pixels, down from 201.5 pixels with the release. The other 27 pictures showed a loss screen or gave the referee too little evidence to locate the plane. [All readings and error pictures](archived-readings.json) · [Camera referee](../referee.py)

| Course | Pictures the referee could score | Wrong or missing with released reader | Wrong or missing with trial |
| --- | ---: | ---: | ---: |
| September | 220 | 0 | 0 |
| October | 207 | 8 | 0 |
| November | 219 | 8 | 0 |
| December | 223 | 8 | 0 |

The trial pairs visible components extending from opposite edges of the playfield before picking an aircraft. An isolated shape near an edge can still be the plane. The regression tests cover both ends of a gate, a gate without a plane and a lone craft near the edge. The complete trial suite passed 542 tests. [Exact change and tests](paired-pillars.patch) · [Test output](source-tests.txt)

## Two fresh courses

The first different decision in the two fresh October flights came at 10.6 seconds. Both saw the same picture. The trial released the climb key and the current pilot kept it held. Ten of 224 decisions differed. By the approach to gate six, both cameras showed precisely the same picture again. At 31.15 seconds the center of each plane was 62 pixels above the opening. Both crashed on the next frame, restarted and cleared one more gate. The October baseline reproduced all 224 decisions and 896 pictures from the previous release check. [October comparison](tracking-the-plane.mp4#t=6) · [Last approach and input receipts](results.json)

On the unplayed February course, 12 decisions differed. The release mislocated the plane on six scorable pictures and missed one. The trial found it on all 220 scorable pictures of its own flight. Both pilots cleared eight gates and were still flying at the time limit. Each of the four games drew 900 frames and answered every one of its 224 turns. The organizer supplied no raw score and saved 0.0. The scores below came from two consecutive camera frames. [February comparison](tracking-the-plane.mp4#t=12) · [Original flights](https://github.com/lucronn/sdcp/releases/download/pictured-pillar-reader/pillar-reader-flights.zip)

| Course | First-life gates, released → trial | First crash, released → trial | Highest confirmed points, released → trial |
| --- | --- | --- | --- |
| October | 5 → 5 | 31.20 s → 31.20 s | 77 → 77 |
| February | 8 → 8 | Both flying at cutoff | 110 → 110 |

The trial fixed the observed tracking error. It needed an additional first-life gate to qualify for release. I kept the current notebook. [Registered decision](registration.md) · [Selected contest notebook](https://github.com/lucronn/sdcp/releases/download/full-frame-flight-reader/sdcp-contest.ipynb)

## Reproduce the measurements

With Python 3.12, Pillow 13.0.0, NumPy 2.5.5, Polars 2.2.0, a C compiler, libjpeg headers, patch and zstd, run this from the public repository root.

```sh
python benchmarks/thrust-flight/pillar-reader/verify.py /tmp/sdcp-pillar-reader
```

The check rebuilds both notebooks from the released source and compares the trial with the downloadable file. It reads the original JPEGs, compares every reported center to the separate camera referee and rescores all four live flights from the organizer's receipts. Each counted gate needs a photograph on approach, inside the opening and after clearance. The trial and the archive of the four fresh flights are available together. [Evidence release](https://github.com/lucronn/sdcp/releases/tag/pictured-pillar-reader) · [Protocol and digests](protocol.json) · [Registration](https://github.com/lucronn/sdcp/issues/122) · [Game and license](../#what-the-player-sees)

For new live games, stage the original public kit using the [flight setup](../README.md). Put the released and trial notebooks in one directory as `sdcp-contest.ipynb` and `trial.ipynb`. The runner checks the game, organizer and notebook digests and uses fresh output directories for the registered pairs.

```sh
python benchmarks/thrust-flight/pillar-reader/run_games.py /path/to/practice-source /path/to/kits /path/to/generalist-gaming-agent.zip /path/to/notebooks /tmp/new-flights
```
