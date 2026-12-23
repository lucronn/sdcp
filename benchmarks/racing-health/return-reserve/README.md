# Can the racer afford the trip back?

The car scores on the green stripe and loses health off it. It used to plan a trip to a blue refill without checking whether it had enough health to get back. I gave it an allowance for the whole trip. On road T its first life lasted **94.20 seconds**, up from **34.50**. That life scored **518**. [Watch the 37-second comparison](return-reserve.mp4) · [Frozen trial](builds.json) · [How the allowance works](registration.md)

| Practice road | Best life, release → trial | Crashes, release → trial | All lives, release → trial |
| --- | ---: | ---: | ---: |
| Linux S | 585 → 537 | 1 → 1 | 647 → 621 |
| Linux T | 249 → 518 | 2 → 1 | 616 → 663 |
| Linux standard | 168 → 168 | 0 → 0 | 168 → 168 |
| Mac S | 479 → 533 | 2 → 1 | 603 → 617 |

Each driver got two minutes on S and T and 30 seconds on standard. Best life takes the highest photographed score in a race. All lives adds the crash cards and the unfinished life at the end. The T trial's last steering request showed 517 before the crash. The next three camera frames and the printed scorecard showed 518. Every one of the 2,694 scheduled Linux decisions in the three paired races arrived and replayed. The trial missed both requirements on S, so I kept the released notebook. [Full scores and selection criteria](results.json) · [Printed scorecards](scorecards.png) · [Original race downloads](archives.json)

## What changed on S

The driver changed 53 of 4,941 decisions when I replayed the released driver's nine archived camera streams. At 11.40 seconds, with one measured row of health, the release's 26-move plan contained 24 moves beyond the return budget. The trial's plan contained zero. Both native and portable solvers reproduced the next four keys on the original picture. [Exact on-camera choices](archived.json) · [Both routes, frame by frame](routes.json)

From the first possible effect of the change through the last picture before the release's crash, the trial spent **30 of 168 frames off the stripe**, against **54** for the release. Its first life lasted until **19.25** seconds and scored **84**, up from **14.65** and **62** on both hosts. The two-minute Linux result still favored the release.

I also changed one request at a time in complete Linux games. Waiting at 6.00 seconds changed 16 pictures. Every picture from 7.10 onward matched the release again, including its 62-point first life. Waiting only at 11.40 scored **57** and crashed at **13.35**. Both cars subsequently crossed a pictured blue square and gained visible health at 12.20. Neither isolated wait reproduced the general trial's 84-point first life. [Steering histories and native prefixes](results.json) · [Refill observations](pickup.json)

## Two crash-free finishes on T

Changing just the first reply at 26.20 seconds and keeping the release afterward scored **654**. Keeping the released reply and switching to the trial afterward scored **662**. Both finished their full two minutes crash-free. [Four-way camera comparison](t-switches.md) · [Final photographed scores](t-cards.png)

## Reproduction

Use Python 3.12, the [practice dependencies](../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt), libjpeg, a C compiler, patch and zstd. From this directory, use a fresh output path. The verifier downloads the raw recordings, checks their hashes, rebuilds both general notebooks and all four diagnostics, and independently replays the scores, clocks and decisions. [Installed suite](installed-tests.txt) · [Two further experiments on road T](t-switches.md)

```sh
python reproduce.py /tmp/sdcp-return-reserve
```
