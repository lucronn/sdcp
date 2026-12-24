# Remembering the road before a crash

The released driver hit the same problem five times. Every crash card said **114**. On its second life the experimental driver recognized the approach, steered right toward a blue health refill and finished the race on that life. Its best life scored **550**. Across the two-minute race, the total rose from **635 to 664**. [Watch the two cameras](../../../media/practice-demos/remembered-racing-approach/second-life.mp4) · [Inspect the scorecards](scorecards.png)

At **19.80 seconds** the car approached the obstacles for the first time. Both players took the same route and crashed at **21.75 seconds**. At **41.40 seconds** both players were looking at identical pixels. The released player sent Left for two ticks. The new player recognized two consecutive measured states from its first life and sent Right for four. The organizer accepted both programs. The camera histories matched for 832 frames and first differed at frame 833. The released player crashed again at **43.35 seconds**. [Accepted keys and camera hashes](measurements.json) · [Original two-minute runs](https://github.com/lucronn/sdcp/releases/tag/remembered-racing-approaches)

Only a pictured result card can teach the driver that a run failed. It saves up to 16 observations leading to that result and remembers at most three such approaches within the game. A match uses the car, health, measured road speed, obstacle positions and steering already accepted by the organizer. After a match the driver can leave the stripe for a visible refill if its sideways path is clear. The participant receives no list of known turns or course numbers. [Player code](planner.patch) · [Continuity and clearance tests](test_failed_road.py) · [Original registration](registration.md)

## Where it helped

Each row compares two independent two-minute runs of the same organizer course. Scores in each column read from the released player to the experimental player. Total counts every completed life and the closing dashboard.

| Course | Crashes | Best life | Total |
| --- | ---: | ---: | ---: |
| Ubuntu 523103, original failure | 5 → 1 | 114 → 550 | 635 → 664 |
| Ubuntu 759951, other crash road | 6 → 6 | 247 → 252 | 603 → 603 |
| Ubuntu 259721, clean reference | 0 → 0 | 680 → 680 | 680 → 680 |
| Ubuntu 649859, fresh | 0 → 0 | 689 → 689 | 689 → 689 |
| Ubuntu 109900, fresh | 0 → 0 | 666 → 666 | 666 → 666 |
| Ubuntu 246015, fresh | 0 → 0 | 686 → 686 | 686 → 686 |
| Ubuntu 184126, fresh | 0 → 0 | 695 → 695 | 695 → 695 |
| Mac 523103, same seed as the first row | 0 → 0 | 666 → 666 | 666 → 666 |

Both players drove all four fresh roads without crashing. The new memory had no failure to learn from, and all **2,396 decisions** on those four roads matched. The registered selection rule required a gain on a fresh road, so this notebook stays experimental. On the second crash road it changed steering at 70.00 seconds, lost five points on that life and recovered five on the final life. All 16 runs supplied 599 decisions and 2,396 camera frames each. [All eight comparisons](measurements.json) · [Ubuntu jobs](https://github.com/lucronn/sdcp/actions/runs/51642440645) · [Selected contest notebook](https://github.com/lucronn/sdcp/releases/tag/last-pictured-flash)

## Reproduce

Use Python 3.12, the [practice requirements](../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt), a C compiler, libjpeg and zstd. Run the following from this directory with an unused work path. The verifier checks each archive, builds both registered notebooks against the pinned organizer, replays their original requests, verifies the first changed control through its accepted key program and reads every score.

```sh
mkdir -p /tmp/sdcp-crash-memory/archives
gh release download remembered-racing-approaches -R lucronn/sdcp \
  -p '*.tar.zst' --dir /tmp/sdcp-crash-memory/archives
python verify.py /tmp/sdcp-crash-memory/archives /tmp/sdcp-crash-memory/check
```

The [historical archive manifest](historical-archives.json) identifies the three recordings used to diagnose the repeat. The selected player reproduced all 1,797 original moves. The [new archive manifest](archives.json) identifies the live comparison. The [source package receipt](package.json) records the frozen notebook, the six compiled helpers and the 822 tests passed after unpacking it. The [experiment record](https://github.com/lucronn/sdcp/issues/205) preserves the selection decision.
