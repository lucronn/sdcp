# Holding the last flight turn for one extra decision

The held-turn player repeated a clearance reversal for one additional 200 ms decision when the organizer confirmed the original input and the ship was still visible. All three notebooks played both new Asteroid Capitalist courses for two minutes each.

| Course | Player | First loss | Total cash | Best game | Ships left | Restarts |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| E | Released | 22.2 s | $2,150 | $2,150 | 3 | 0 |
| E | Earlier clearance | 21.8 s | $1,950 | $1,930 | 8 | 1 |
| E | Held turn | 21.8 s | $1,870 | $1,870 | 8 | 1 |
| F | Released | 35.8 s | $2,010 | $2,010 | 4 | 0 |
| F | Earlier clearance | 55.8 s | $2,200 | $2,200 | 1 | 0 |
| F | Held turn | 22.8 s | $2,280 | $2,280 | 2 | 0 |

On course E the first hold changed a control at **32.4 seconds**. The two players saw 162 matching pictures through that decision. The organizer accepted the original reversal at frame 645 and the new movement followed at decision frame 648. The trial made 14 different follow-up movements over the full game.

Both clearance players had already lost their first ship at 21.8 seconds on E before the new hold changed any control.

On course F the first hold changed a control at **22.0 seconds**. The two players saw 110 matching pictures through that decision. The organizer accepted the original reversal at frame 437 and the new movement followed at decision frame 440. The trial made 13 different follow-up movements over the full game.

The same released and earlier-clearance notebooks also played courses C and D. Across all four two-minute courses C through F, the release earned $8,630 and the earlier clearance trial earned $8,450. The held-turn trial first played on E and F. [Earlier two courses](../clearance/README.md)

The six original camera directories contain **3,600 picture paths** and **3,120 different JPEGs**. Every path was checked against its picture digest. Storing shared photos as archive hard links reduced the download from **110.2 MB to 97.0 MB** (11.9%). Both archives used the same contents, order and zstd level. Extracting the smaller one restores every original camera path and control receipt. [Exact byte counts](archive-sizes.json) · [Archive writer and extraction check](pack.py)

On the Mac, sharing 480 identical camera files reduced the allocated blocks for these six camera directories from **158.4 MB to 138.4 MB**. Every original path was re-read and checked after the operation. [Local storage measurement](local-camera-storage.json)

Each game supplied 599 decisions. The cash measure is the confirmed sum of the balances across games started during the two minutes. The organizer supplied no raw competition score. Three receipt tests and the 697-test participant suite passed on the Mac. [Tests](tests.txt) · [Registered rule](registration.md) · [Frozen notebook identities](identity.json) · [All six scorecards](results.json)

At the first held turn on F, a mark was visible to the right of the ship while the downward sector showed 40 pixels of clearance. I then checked the six cameras for at least 30 pixels ahead and a mark within 15 pixels elsewhere. On the held F game this occurred on 71 accepted movements and within 0.4 seconds before 4 of 6 confirmed ship losses. I picked these distances after looking at F. [Measurements for each game](nearby-marks.json) · [Measurement code](nearby_marks.py)

Run `python restore.py CACHE_DIRECTORY` to rebuild all three notebooks and reproduce the original two calibration recordings and all six fresh scorecards. Use Python 3.12 or later, Pillow, Polars, patch and a version of tar that supports zstd. [Source patch](agent.py.patch) · [Original camera download](downloads.json)

## Holding an accepted turn through the next game decision

Across two new two-minute courses, the released player earned **$4,160**, the earlier clearance trial earned **$4,150** and holding its turns earned **$4,150**. The released player stays selected. Sharing identical JPEGs reduced the six-game download from **110.2 MB to 97.0 MB** with every camera path preserved. [Six scorecards and confirmed movements](https://github.com/lucronn/sdcp/blob/main/benchmarks/flight-closing/stock-clock/steering/held-clearance/README.md) · [Original game pictures](https://github.com/lucronn/sdcp/releases/download/flight-visible-position-trials/held-clearance-cameras.tar.zst) [Watch the game cameras](hold-one-turn.mp4#t=0.1)

## Smaller replay archives from the same game pictures

Storing the original game JPEGs in play order made two earlier four-game archives **6.70% and 6.76% smaller**. Both passed the 3% target. The six games where I first tried it went from **97.05 MB to 90.46 MB**. I extracted both orders and checked all 8,400 picture paths and 70 control and game receipt files against the originals. New archives use play order by default. The digest-order option reproduced the original download byte for byte. [Measurements, archive command and public source files](https://github.com/lucronn/sdcp/tree/main/benchmarks/flight-closing/stock-clock/steering/held-clearance/archive-order)
