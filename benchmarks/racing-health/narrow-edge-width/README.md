# Is the obstacle narrower than the car?

On the two turns that split the current driver from the [health pilot](../stripe-time-by-health/), the orange obstacle was 34 pixels ahead on the first road and 36 on the second. In each case the projected car edge touched it on the second of four steering ticks. Their widths were 8 and 18 pixels on the 256-pixel road. The car is 16 pixels wide. When the current driver would take a wider escape, the trial keeps the ordinary turn if the car has more than half health, the escape costs over half the next interval, and every edge contact belongs to one fully visible obstacle narrower than the car. With insufficient evidence it takes the escape the current driver would have taken. [Original pictures and measurements](approaches.json) · [Participant change](planner.patch) · [Installed checks](package.json)

## The car steered around the wider obstacle

I tested a driver that measures the orange obstacle against the width of its own car. Beside an **8-pixel obstacle**, it stayed on the scoring stripe and finished with **396 points and one crash**. The current driver scored **260** and crashed twice. Beside an **18-pixel obstacle**, it took the wider turn. It finished with **420 points and one crash**. The current contest driver scored **417** on that road, and the earlier health-only pilot scored **237**.

On twelve new roads both drivers scored **6,942 points with five crashes**. All 7,188 steering decisions and 28,752 camera frames matched. I kept the current contest download. Next I’ll revisit road 259721, where both drivers crashed twice and peaked at 250.

The sixteen road pairs supplied 9,584 decisions and 38,336 camera frames per notebook. Replaying the trial from the original organizer packets reproduced every reply. All 16 original pairs finished their full clocks. Each independent starting image was distinct from the 142 earlier layouts in the comparison.

Three new roads produced a crash. Across 1,009 subsequent decisions, the driver compared 12 wider turns. The current rule allowed 5 of them. Of those, 0 cost more than half of the next steering interval. On 140916 the width trial first steered differently from the current driver at 103.40 seconds, beside an 8-pixel mark. Both had already taken the wide turn at 75.80 seconds.

On macOS the trial matched the current notebook on 596 of 596 decisions and 596 of 596 decision pictures across the four public game openings. The release notebook’s Mac run came from the earlier stripe-time experiment. The trial also matched 746 archived decisions from the three other stock games and Hextris. The installed package passed 757 tests. The reported Mac pair uses the same practice date and seed salt with every decision picture hashed. Two earlier trial runs lacked matching seeds or complete image hashes and were excluded from the comparison.

[Watch the side-by-side](obstacle-width.mp4) · [Measured scores and contacts](results.json) · [Game scorecards](scorecards.png) · [Mac opening checks](mac-openings.json) · [Other recorded games](other-games.json) · [Archive checksums](archives.json) · [Original cameras and tested notebook](https://github.com/lucronn/sdcp/releases/tag/racing-narrow-edge-width)

### Four familiar roads

Adding up the best life on each road gave the current driver 1,580 points with six crashes and the trial 1,719 with five.

| Road | Current best | Trial best | Current crashes | Trial crashes | Narrow turns taken on the stripe |
| --- | ---: | ---: | ---: | ---: | ---: |
| 231277 | 260 | 396 | 2 | 1 | 2 |
| 140916 | 417 | 420 | 1 | 1 | 1 |
| 669952 | 657 | 657 | 1 | 1 | 0 |
| 501688 | 246 | 246 | 2 | 2 | 0 |

### Twelve independent roads

| Road | Current best | Trial best | Current crashes | Trial crashes | Narrow turns taken on the stripe |
| --- | ---: | ---: | ---: | ---: | ---: |
| 369061 | 364 | 364 | 1 | 1 | 0 |
| 997266 | 691 | 691 | 0 | 0 | 0 |
| 773938 | 661 | 661 | 0 | 0 | 0 |
| 957090 | 676 | 676 | 0 | 0 | 0 |
| 606925 | 313 | 313 | 2 | 2 | 0 |
| 259721 | 250 | 250 | 2 | 2 | 0 |
| 310932 | 664 | 664 | 0 | 0 | 0 |
| 735973 | 671 | 671 | 0 | 0 | 0 |
| 861508 | 640 | 640 | 0 | 0 | 0 |
| 428288 | 669 | 669 | 0 | 0 | 0 |
| 406886 | 698 | 698 | 0 | 0 | 0 |
| 190837 | 645 | 645 | 0 | 0 | 0 |

## Registered comparison

Give both frozen notebooks two minutes on four familiar roads and on the first twelve distinct six-digit draws from Python Random seeded with 202612232037 that do not appear in the racing benchmarks at a50c7ccf. Alternate which notebook starts. Retain every original. Allow one paired repeat for an incomplete clock. A measured race requires 599 accepted decisions and 2,396 camera frames. Match the drivers through their first scorecard and reproduce every trial reply from the organizer packets. Score each road by its best pictured life. [Roads](courses.json) · [Notebook identities](builds.json)

On 231277 require at least 374 points and at most one crash. On 140916, 669952 and 501688 require at least the current score and no additional crashes. Report the independent roads separately. To claim an independent gain, the rule must change a real choice and improve at least one independent road’s score or crash count. Total scores must hold or rise, crashes must hold or fall, and camera and inputs must match on every originally clean road. This is a practice comparison. A release decision needs the full organizer compatibility and notebook handoff checks.

## Reproduce the scores and steering

Run these commands in this study directory with Python 3.12, NumPy, Pillow, Polars and zstd. The kit directory contains the public organizer’s `gga` package. The checker verifies the archive sizes and digests, rebuilds all sixteen road pairs’ measurements and compares the two Mac opening circuits.

```sh
gh release download racing-narrow-edge-width -R lucronn/sdcp --dir /tmp/width-assets
mkdir /tmp/width-participant
tar -xzf /tmp/width-assets/practice-source.tar.gz -C /tmp/width-participant
python results.py /tmp/width-evidence /tmp/width-participant /path/to/organizer-kit --restore /tmp/width-assets
```
