# The racing change that won on Mac and lost on Linux

On road F the new driver reached **650 points in one life** on my Mac. The current driver crashed three times and reached 342. On Linux the current driver scored **575 with one crash**. The trial scored **501 with two**. I kept the current contestant. [Watch the two Linux drivers](seven-roads.mp4#t=0.1) · [Mac finish pictures](first-road.jpg) · [Registered comparison](registration.md)

| Practice road | Time | Best points, current → trial | Crashes, current → trial |
| --- | ---: | ---: | ---: |
| F · original crash road | 120 s | 575 → 501 | 1 → 2 |
| G | 45 s | 250 → 251 | 0 → 0 |
| E | 120 s | 677 → 686 | 0 → 0 |
| A · refill road | 30 s | 165 → 165 | 0 → 0 |
| Standard | 30 s | 171 → 171 | 0 → 0 |
| K · previously unseen | 120 s | 379 → 665 | 1 → 0 |
| L · previously unseen | 120 s | 661 → 642 | 0 → 0 |

Each row is the first attempt by both frozen notebooks on one Ubuntu worker. Points are the highest score visible in a single life. The public organizer left the raw racing score blank and saved 0.0. These are practice results. On E the current driver received **598 of 599** scheduled decisions. Its first reply arrived on frame 9, after the frame-8 decision was due. The comparison kept that original run and failed the completeness check. [All scores and checks](results.json) · [Frame-8 receipt](e-audit.json) · [Printed scorecards](result-cards.png) · [Original jobs and camera archives](archives.json)

## What changed in the driver

The car plans 26 moves ahead from the road it can see. At speed, part of a proposed path can reach above the top of the picture. The trial charges a small steering cost for each such move. On the current driver's recorded F pictures, the two planners chose 170 and 93 partly unseen paths out of the same 586. On its own Mac run the trial still chose 344 partly unseen paths. The rule lets it take that risk. [Same-picture comparison](coverage.json) · [Planner change](planner.patch) · [Independent short-route tests](test_coverage.py)

On road F both notebooks gave the same first **62 commands** across Mac and Linux. At **12.6 seconds** both machines showed 66 points and had the same keys held and queued. The pictures differed at 9,225 of 409,600 pixels. The Mac command moved up twice before turning left. Linux moved up once, turned left, then moved up again. [Exact commands and both original images](first-different-turn/comparison.json)

I replayed those 62 Linux commands, then exchanged the two original four-picture sequences while holding the other request fields fixed. The steering followed the pictures in all four combinations. This isolates the first command difference. [Four replays](first-different-turn/crossed-inputs.json) · [Run the comparison](compare_inputs.py)

The current driver passed its 706 installed tests. The trial's three added tests passed. One existing test failed at both road edges. Its eighth command moved down after the car finished returning to the scoring stripe. The race on F also missed both requirements for promotion. [Installed test output](installed-tests.txt) · [Current contest notebook](https://github.com/lucronn/sdcp/releases/tag/longer-corridor-first)

## Replay the first attempts

The archives contain the original pictures, tool requests, accepted controls, organizer result rows and score receipts. The verifier rebuilds both notebooks, checks each archive, replays the 5,835 recorded decisions and recomputes the scores and selection. [Raw recordings](https://github.com/lucronn/sdcp/releases/tag/racing-camera-boundary) · [Rebuild and replay script](verify.py)

Use Python 3.12, a C compiler, libjpeg, patch and zstd.

```sh
python -m pip install -r benchmarks/submission-output/public-roster/owned-reader/arm-linux/requirements.txt
python benchmarks/racing-health/visible-lookahead/verify.py /tmp/sdcp-racing-camera
```
