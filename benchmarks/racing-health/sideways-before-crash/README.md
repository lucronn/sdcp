# Can a 50-millisecond sideways move arrive before the crash?

On practice road 259721 the car crashed at 37.90 and 75.85 seconds. Its right and left moves were scheduled for 37.95 and 75.90. Test each life in a separate native game. The control is the selected contest notebook, which exactly matched all 599 choices and 2,396 pictures of the width trial on this road. [Earlier two-life replay](../narrow-edge-width/obstacle-width.mp4) · [Original organizer capture](https://github.com/lucronn/sdcp/releases/download/racing-narrow-edge-width/width06.tar.zst)

## What the camera showed

| Changed turn | Contest driver | Earlier turn |
| --- | --- | --- |
| First life, right 150 ms earlier | Crashed at 37.90 s with 209 points | Crashed at 38.10 s with 208 points |
| Second life, left 100 ms earlier | Crashed at 75.85 s with 208 points | Crashed at 75.85 s with 208 points |

Both turns reached the game on the first tick available to that reply. The first changed picture appeared at 37.85 seconds in the right-turn run. In the left-turn run, it appeared at 75.85 seconds, already on the crash screen. Neither turn raised the affected life’s score. [Synchronized player cameras](earlier-steering.mp4) · [Printed scores](scorecards.png) · [Frame-by-frame measurements](measurements.json)

After its first crash, the right-turn run stayed on the road until time ran out. Its second life reached **468 points**. The control crashed twice and finished its third life with **250 points**, its best of the three. The unmodified driver chose every move after the one reordered reply. Each notebook replayed all 599 of its own decisions. When the contest driver replayed the two experiments’ camera packets, its only disagreement in each was the registered turn. The control also matched all 2,396 original pictures. All three first runs completed. [Three original races](https://github.com/lucronn/sdcp/releases/tag/racing-sideways-before-crash) · [Archive sizes and hashes](archives.json)

A concrete earlier choice is visible at 37.40 seconds. The car asked for four down ticks. By 37.80, immediately before the right turn could change the picture, the driver measured just 7% colored fill in the car. Testing that earlier descent would give the driver time to change course before most of the fill disappears. [Camera readings](measurements.json) · [Original controls](https://github.com/lucronn/sdcp/releases/tag/racing-sideways-before-crash)

## Registered comparison

Move the one sideways tick to the front of its original reply. On life one the selected driver requests up, up, up, right. The trial requests right, up, up, up. On life two it changes up, up, left, neutral to left, up, up, neutral. Each diagnostic computes the ordinary reply first, checks the original picture and game clock, and hands every subsequent decision back to the selected driver. [Original pictures and keys](choices.json) · [Frozen notebooks](builds.json)

Give all three notebooks two minutes on the organizer gateway. Require an unchanged control with 599 replies and 2,396 camera frames matching the archived control. For each intervention require the same earlier replies and pictures through the first possible effect, and the four intended keys on the organizer’s timeline. The second-life run must preserve the first crash and score. Count a recovery only if the affected life both lasts longer and earns more points. An unfinished life ends at the two-minute limit for this comparison. Retain any ineligible first run and allow one repeat. These single-picture experiments measure timing on this road. [Test record](https://github.com/lucronn/sdcp/issues/169)

## Reproduce the comparison

From this directory, use Python 3.12+, NumPy, Pillow, Polars, zstd and a C compiler. The organizer kit directory contains the public `gga` package. Pick a fresh output directory. The checker rebuilds all three notebooks, verifies the capture hashes and replays the captured packets through each driver before it compares the scores.

```sh
gh release download racing-sideways-before-crash -R lucronn/sdcp --dir /tmp/sideways-inputs
gh release download racing-narrow-edge-width -R lucronn/sdcp -p width06.tar.zst --dir /tmp/sideways-inputs
gh release download racing-retry-fresh-roads -R lucronn/sdcp -p practice-source.tar.gz --dir /tmp/sideways-inputs
python verify.py /tmp/sideways-inputs /tmp/sideways-inputs/practice-source.tar.gz /path/to/organizer-kit /tmp/sideways-rebuilt
```
