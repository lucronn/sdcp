# Three pixels changed the first turn

At 3.4 seconds on the same seed, the installed player read the ship at **(25, 71)** on both hosts. It turned right on Mac and continued down on Debian. The flight had already taken different steering inputs about 21 seconds before the first Mac shield recheck.

![Six real ship crops, measured positions and the two steering directions.](turn-pictures.png)

At 3.2 seconds the white hull was centered at **y=60.19** on both original pictures, measured over 722 bright native pixels per host. On the 200-pixel-wide board, two candidate positions tied **92–92** on Mac. The reader took the first one, y=58. On Linux the scores were **92–102** and it took y=61. It used the change from that position to estimate the next position and decide whether to turn the corner.

I replayed each original history through the installed player. On either host’s current picture, supplying the previous Mac reading produced **right**. Supplying the previous Linux reading produced **down**. The first difference in the full control requests was at 2.8 seconds. The first different movement key was at 3.4 seconds. [Verified readings and exchanged positions](result.json) · [Frozen study](https://github.com/lucronn/sdcp/issues/68)

## Measuring the whole bright patch

The new estimator averages the supported white samples in a 9 × 9 patch around the original maximum. I compared both readings with a separately measured center from each original image at its native resolution.

On a held-out Mac seed, **371 pictures** had an eligible reference. Mean error fell from **1.38 to 0.46 pixels** on the 200-wide board. The 95th percentile fell from **1.86 to 0.91 pixels**. Both readers detected the ship on the same 389 of 449 turns. These figures measure position, not game earnings. [Mac measurements](mac-localization.json) · [Registered thresholds](https://github.com/lucronn/sdcp/issues/68#issuecomment-7898644202) · [Byte-table scorer correction](https://github.com/lucronn/sdcp/issues/68#issuecomment-7898647494)

Coordinate extraction took **24.6 µs** with the installed reader and **30.6 µs** with the trial on Mac. The median paired increase was **5.4 µs** per call over 20 alternating rounds of 447 non-menu pictures. Timing starts after the hull density image is built. [Raw CPU measurements](mac-timing.json) · [Timing script](timing.py)

On Debian Linux, **365 pictures** qualified on that same held-out seed. Average error fell from **1.37 to 0.46 pixels** and the 95th percentile fell from **1.82 to 0.87**. Both readers detected the ship on the same 378 of 449 turns. The replay pauses the earlier flight at 3.2 seconds to show the two readings, then shows the results from the separate test flight. [Watch the comparison](ship-center.mp4) · [Linux measurements](linux-localization.json) · [Fresh-game test criteria](https://github.com/lucronn/sdcp/issues/68#issuecomment-7898720233)

The navigation trial then played two fresh Mac courses. It earned **$3,260 versus $3,320** and finished with **7 ships versus 9**. The installed player stays in place. [Both courses and game scorecards](games/)

## Reproduce

From the repository root with Python 3.12, Pillow and NumPy installed:

```sh
gh release download flight-shield-recheck-evidence --pattern decision-pictures.tar.gz --pattern linux-clock-prefix.tar.gz --pattern linux-full-pictures.tar.gz
python benchmarks/flight-shield-centers/platform-turn/verify.py decision-pictures.tar.gz linux-clock-prefix.tar.gz --check benchmarks/flight-shield-centers/platform-turn/result.json
python benchmarks/flight-shield-centers/platform-turn/localization.py decision-pictures.tar.gz --check benchmarks/flight-shield-centers/platform-turn/mac-localization.json
python benchmarks/flight-shield-centers/platform-turn/localization.py linux-full-pictures.tar.gz --check benchmarks/flight-shield-centers/platform-turn/linux-localization.json
python benchmarks/flight-shield-centers/platform-turn/center_replay.py decision-pictures.tar.gz linux-full-pictures.tar.gz ship-center.mp4
```
