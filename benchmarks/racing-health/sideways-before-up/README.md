# Recognizing a sideways escape before moving up

On two roads, a single registered turn took a first-life crash to a clean finish. The new notebook looks for the opportunity in its own pictures. It reads the same car, scoring stripe, orange edge mask and accepted keys as the selected driver. When its ordinary move goes up toward a projected overlap, it checks for a full second of clear road and can take a sideways route. It uses the cost-ordered search and rearms after a pictured racing menu. The participant code has no recorded image identities, seeds or target frames. [Participant change](planner.patch) · [Frozen notebooks](builds.json) · [Registered criteria](https://github.com/lucronn/sdcp/issues/176)

On the 4,792 archived control decisions, the candidate's first changed turn on each crash road reproduced the registered choice. Independently replaying both recorded winning trajectories, it chose every one of their 1,198 steering replies. Five of the six clean roads also contained a changed turn on the original pictures. [Original-camera replay](frozen.json) · [Preceding native results and timings](../two-fresh-road-turns/)

## Eight native head-to-head races

The current driver crashed with 378 and 391 points on two practice roads. The experimental notebook spotted both turns for itself and finished with **655 and 648**. All 4,792 camera frames matched the two earlier winning runs. [Watch the synchronized cameras](sideways-escape.mp4#t=0.1)

Across eight familiar roads, the combined best scores went from **4,747 to 5,272** and crashes went from **2 to 0**. All six previously clean roads still finished. Three lost **22, 10 and 1 point**. I kept the current contest notebook. On the two largest losses, the new car made three consecutive sideways moves. Both rescued cars needed only two. The next test measures whether a shorter turn can keep those points. [Next steering test](https://github.com/lucronn/sdcp/issues/177)

| Course | First changed reply | Current best | New best | Crashes, current → new |
| --- | --- | ---: | ---: | ---: |
| 242189 | All replies matched | 654 | 654 | 0 → 0 |
| 736006 | 2.40 s | 665 | 643 | 0 → 0 |
| 165184 | 40.20 s | 645 | 668 | 0 → 0 |
| 230145 | 42.20 s | 665 | 664 | 0 → 0 |
| 341528 | 2.00 s | 678 | 668 | 0 → 0 |
| 680897 | 65.00 s | 378 | 655 | 1 → 0 |
| 820648 | 67.00 s | 391 | 648 | 1 → 0 |
| 601194 | 62.20 s | 671 | 672 | 0 → 0 |

Each notebook played for two minutes on Ubuntu x86-64 and chose its moves from its own camera. On 7 roads at least one turn changed. Every completed control reproduced its earlier steering and every delivered picture. The two winning trials also reproduced all 599 steering decisions and 2,396 pictures apiece. Scores are read from the game screen. The organizer's practice gateway reported null and saved zero. [Measurements](results.json) · [Original scorecards](scorecards.png) · [Complete camera fingerprints](references.json)

All eight original pairs completed their decision clocks. [Original hosted practices](https://github.com/lucronn/sdcp/actions/runs/51458471587) · [Checksum and run for every archive](archives.json)

The experimental notebook passed 761 installed tests and compiled all six native helpers. Across the four standard 30-second Mac game openings, 596 of 596 steering or game replies matched the current notebook and 596 of 596 decision pictures matched. [Mac openings](mac-openings.json) · [Rebuildable source and notebook](https://github.com/lucronn/sdcp/releases/tag/racing-sideways-before-up)

## Reproduce

Download the release assets into one directory and use the organizer kit pinned in the repository. From this directory run the following in the practice Python environment, with zstd and a C compiler available. The output directory is created by the verifier.

```sh
python verify_archives.py /path/to/release-assets /path/to/organizer-kit /tmp/sideways-verified
```

The verifier checks the 102 organizer files, rebuilds both notebook hashes, replays every native capture and compares the Mac openings. The earlier two studies supply the original references. [Previous eight courses](../hold-the-racing-escape/) · [Two registered winning turns](../two-fresh-road-turns/)
