# How much of the stock maze fits on headless Linux?

In the same 14-minute allowance, changing the renderer from SwiftShader to Mesa let x86-64 play **7:36**, up from **4:50**. On ARM64 it played **7:23**, down from **7:48**. All four runs hit the wall-time cap before the ten-minute game ended.

Both machines played Blarglike twice, in opposite order across machines. Each pair used the same released notebook, public seed and browser executable. Only the trial gateway gained the Debian Mesa graphics libraries and the surfaceless EGL setting. The participant always ran in the stock image. This was one full-length maze per configuration on each host. [Registered rules](https://github.com/lucronn/sdcp/issues/94#issuecomment-7975778611) · [Native game jobs](https://github.com/lucronn/sdcp/actions/runs/51224212033)

| Linux host | Gateway | Actual renderer | Game time | Drawn / reached frames | Applied / reached decisions | Wall time available for play¹ |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| x86-64 | Stock | SwiftShader | 4:50.65 | 5,812 / 5,813 | 1,452 / 1,452 | 784.9 s |
| x86-64 | Mesa packages | llvmpipe | 7:36.25 | 9,124 / 9,125 | 2,280 / 2,280 | 793.7 s |
| ARM64 | Stock | SwiftShader | 7:48.35 | 9,366 / 9,367 | 2,340 / 2,340 | 794.2 s |
| ARM64 | Mesa packages | llvmpipe | 7:23.30 | 8,865 / 8,866 | 2,215 / 2,215 | 793.9 s |

¹ The organizer reserved 30 seconds to stop the game. The remaining allowance after loading was available to play. The complete gate requires 600 game seconds, 12,000 drawn frames, at least 99% of 2,999 replies, and a clean run without hitting the cap. [Exact clocks, counters and scores](results.json) · [Scoring code](compare.py)

The player delivered every reply due before the cutoff in all four runs, with zero callback errors. Each organizer counted one fewer drawn picture than the final game clock implied. That one frame kept the x86-64 gain of 165.60 seconds from satisfying the registered rule. ARM64 lost 25.05 seconds. We kept Mesa as an opt-in practice setting.

## Check the renderer before playing

The blank-page command reported the same browser executable, version and renderer family as the full game in 4 of 4 checks within 30 seconds. The checks took 0.69–1.09 seconds, including container startup and checksum verification. [Four reports](https://github.com/lucronn/sdcp/actions/runs/51225524287) · [Command](probe.py)

The first diagnostic tried to read the browser command line and returned four errors. The corrected version explicitly launches the only installed headless shell by its known path. [First diagnostic](probe-setup/archives.json) · [Original job log](https://github.com/lucronn/sdcp/actions/runs/51225177268)

```sh
gh workflow run headless-maze-mesa.yml -R lucronn/sdcp -f phase=probe
```

## What the Mac player could do with ten minutes

On a separate run of the same public seed, the Mac played all 2,999 decisions. It reached **9,102** with 123 nutrients on floor 74. Two original pictures confirmed the score at 597.6 seconds. Each point below is the highest score confirmed by then on the Mac camera. The Linux organizer output is recorded separately. [Original score strip](best-hud.png) · [Mac readings](mac-scores.json) · [18-second replay](maze-headless-clock.mp4#t=0.1)

| Linux time mark | Mac game time | Highest confirmed Mac score by then |
| --- | ---: | ---: |
| x86-64 stock | 4:50.65 | 2,176 |
| x86-64 Mesa packages | 7:36.25 | 5,280 |
| ARM64 stock | 7:48.35 | 5,586 |
| ARM64 Mesa packages | 7:23.30 | 4,982 |

## Verify the pictured scores

The full camera is **505.4 MB**. The **14.5 MB** score download keeps the top 40 of 1,000 rows from every original at full width and the original decision log. All 2,357 JPEGs map to 1,514 distinct RGB strips. Each was compared pixel for pixel with the original. Both formats reproduce every confirmed score change and time. [Full camera](https://github.com/lucronn/sdcp/releases/download/headless-maze-clock/mac-stock-maze-cameras.tar.zst) · [Score strips](https://github.com/lucronn/sdcp/releases/download/headless-maze-clock/mac-score-strips.zip) · [File sizes and checksums](archives.json)

The same ten-minute score check ran **11.4× faster on the Mac, 10.6× on x86 Linux and 9.0× on ARM Linux** using the compact recording. Each host ran four pairs of checks in alternating order after warming both formats. Download time is excluded. [Timing receipts and direct capture command](score-check.md)

Use Python 3.12 or later, Pillow 13.0.0 and Polars 2.2.0. Run these commands from this directory. The first verifies both native scorecards and the compact score evidence. The second also compares every crop with the full JPEG recording and requires tar with zstd support.

```sh
python restore.py CACHE_DIRECTORY --strips-only
python restore.py CACHE_DIRECTORY
```
