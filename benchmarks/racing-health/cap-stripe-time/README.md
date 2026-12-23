# How much of the scoring stripe is one wider turn worth?

On the first turn that separated two recorded drivers on road 231277, going wide kept the car on the green scoring stripe for just one of the next four ticks. Ordinary steering kept it there for all four. On road 669952, going wide gave up two ticks. On 140916, it gave up none. The driver can measure this difference from the road image and the arrow keys already in flight. [Prior races](../confirm-the-crash/) · [Participant change](planner.patch)

Replaying the frozen candidate through each original camera history reproduced every prior reply up to the first changed turn. It rejected the three-tick expense on 231277 and kept the two other turns. [All three pictures, directions and choices](prior-choices.json)

## One steering limit gained 136 points on one road and lost 180 on another

I tested a driver that would give up at most half its next steering interval to avoid the edge of an obstacle. On one road it kept a car with 83% health on the scoring stripe and reached **396 points with one crash**, up from **260 with two**. On another it made the same choice with 38% health. That car crashed again. Its best score fell from **417 to 237**.

On 16 new roads the drivers each scored **10,491 points** with **one crash**. The cap never changed a steering choice on those roads. All 9,584 decisions and 38,336 camera frames matched. I kept the previous contest download.

Across the eight familiar roads, the earlier driver scored 3,524 with 10 crashes. The capped driver scored 3,483 with 10 crashes. On 669952 the result was 657 points and 1 crash with the selected driver and 657 points and 1 crash with the limit. On 140916 it was 417 points and 1 crash with the selected driver and 237 points and 2 crashes with the limit.

The checker reproduced all 14,376 candidate replies from the saved organizer packets. Each original pair finished its scheduled clock. The fresh layouts were distinct from all 126 earlier starting layouts. On the new roads, 95% of the recorded round trips from organizer request to notebook reply took at most 7.5 ms for the capped driver and 7.6 ms for the earlier driver. These wall-clock timings include the local relay.

Both notebooks matched controls and camera pictures across all 596 decisions in the four organizer openings on macOS. The three other stock games matched on Ubuntu, both official save layouts produced the expected placeholder, and the installed package passed 756 tests. The scores above come from the game screen during practice.

[Watch the comparison](stripe-budget.mp4) · [All scores and declined turns](results.json) · [Scorecards](scorecards.png) · [Build checks](qualification.json) · [Organizer checks](stock.json) · [Archive checksums](archives.json) · [Original recordings and notebook](https://github.com/lucronn/sdcp/releases/tag/racing-stripe-time-budget)

### Eight familiar roads

| Road | Previous best | Capped best | Previous crashes | Capped crashes | Turns declined by the cap |
| --- | ---: | ---: | ---: | ---: | ---: |
| 231277 | 260 | 396 | 2 | 1 | 2 |
| 140916 | 417 | 237 | 1 | 2 | 4 |
| 669952 | 657 | 657 | 1 | 1 | 0 |
| 846395 | 665 | 665 | 0 | 0 | 0 |
| 518136 | 371 | 371 | 1 | 1 | 0 |
| 501688 | 246 | 249 | 2 | 2 | 1 |
| 117802 | 558 | 558 | 2 | 2 | 0 |
| 519757 | 350 | 350 | 1 | 1 | 0 |

### Sixteen new roads

| Road | Previous best | Capped best | Previous crashes | Capped crashes | Turns declined by the cap |
| --- | ---: | ---: | ---: | ---: | ---: |
| 132488 | 635 | 635 | 0 | 0 | 0 |
| 883828 | 679 | 679 | 0 | 0 | 0 |
| 616635 | 664 | 664 | 0 | 0 | 0 |
| 571416 | 478 | 478 | 1 | 1 | 0 |
| 899912 | 635 | 635 | 0 | 0 | 0 |
| 960671 | 683 | 683 | 0 | 0 | 0 |
| 515679 | 672 | 672 | 0 | 0 | 0 |
| 958231 | 668 | 668 | 0 | 0 | 0 |
| 532440 | 658 | 658 | 0 | 0 | 0 |
| 513116 | 684 | 684 | 0 | 0 | 0 |
| 825211 | 668 | 668 | 0 | 0 | 0 |
| 728130 | 700 | 700 | 0 | 0 | 0 |
| 949091 | 667 | 667 | 0 | 0 | 0 |
| 883295 | 701 | 701 | 0 | 0 | 0 |
| 796931 | 641 | 641 | 0 | 0 | 0 |
| 246559 | 658 | 658 | 0 | 0 | 0 |

## Registered before the races

Compare the selected notebook to one that accepts the wider turn after a crash only if it gives up at most half of the coming steering interval. Both use the same checks for visible edge contact, height and turn direction. Give each notebook two minutes on eight familiar roads and 16 new ones. The new numbers are the first sixteen distinct six-digit draws from Python Random seeded with 202612231956, skipping six-digit numbers in the checked-in racing studies at f469bbb9. Alternate which notebook starts. [Road numbers](courses.json) · [Frozen notebooks](builds.json)

Require at least 374 points and at most one crash on 231277. On 140916 and 669952 require at least the selected score with no additional crash. The eight familiar roads together must rise in points with no more crashes. The sixteen fresh roads must hold or improve both totals and preserve every clean run. Score each road by its best pictured life. Verify identical cameras and controls through the first crash decision, or through the finish of a clean run. Each driver must answer 599 decisions and receive 2,396 camera frames. Retain any incomplete original and allow one paired repeat. Report where the rule actually rejected a turn. Before selecting a notebook, require the installed tests, the other stock games, the full four-game organizer opening circuit and both save layouts.

## Reproduce the comparison

Use Python 3.12, Pillow, NumPy, Polars and zstd. The kit path contains the gga package from the public organizer bundle. Run these commands in this study directory. The verification checks the archive hashes, both camera streams, each native decision and all published score rows.

```sh
gh release download racing-stripe-time-budget --repo lucronn/sdcp --dir /tmp/stripe-budget-assets
mkdir /tmp/stripe-budget-player
tar -xzf /tmp/stripe-budget-assets/practice-source.tar.gz -C /tmp/stripe-budget-player
python results.py /tmp/stripe-budget-recordings /tmp/stripe-budget-player /path/to/organizer-kit --restore /tmp/stripe-budget-assets
```
