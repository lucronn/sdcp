# Can the racer wait for one clearer picture?

When debris hid the car on road 680443, the program already on the game's input timeline would leave the car touching the observed edge of an obstacle on two of the next four actionable ticks. On O and 518136, the same projection left the car clear on all four. A steering change on those two roads had lowered the score. [Measured camera paths and controls](../recovery-reply-exchange/pictured-paths.json) · [Previous 38-road result](../previous-car-fill)

The racer now asks whether letting the existing keys run would bring its partly visible car into contact with a pictured obstacle before another reply could act. It measures the last known scrolling speed, applies queued keys in order and checks the footprint against the orange mask and its confirmed edges. If the car can coast through those ticks, the ordinary unknown-car behavior gets one more camera picture. Ordinary car readings go directly to the existing planner. [Participant change](planner.patch) · [Frozen notebooks](builds.json) · [Installed source package](package.json)

## Registered comparison

Run the selected release and the frozen candidate for two minutes each on 680443, 518136 and O. Require both more points and fewer crashes on 680443, with no points lost or crashes added on either of the other roads. Apply the same per-road nonregression check to all 35 remaining familiar roads if the first three pass.

The eight further unopened layouts are 486597, 703201, 409469, 442089, 482755, 669952, 508495 and 626049 from Python's `Random(518136).sample(range(100000,1000000),8)`. Their opening fingerprints must be new and distinct. Require at least the release's combined best-life score, no additional total crashes and preservation of every clean finish in this group. The three other stock games, both save layouts, the 737 installed tests and a reproducible notebook must also pass. Preserve every original attempt and allow one paired repeat only for a missed native clock. [Registered courses](courses.py) · [Score and clock checks](compare.py)

## Three fresh pairs

The candidate scored **675 with zero crashes** on 680443. The released driver scored **259 with two crashes**. On 518136 both scored 374 with one crash and on O both scored 642 without crashing. Every one of the 599 controls and 2,396 camera frames matched on those last two roads. Across the selected racer's 38 archived histories, the new policy changed just two of 21,862 replies. Both were on 680443. [Scores and camera comparisons](primary.json) · [Archived control comparison](prior-decisions.json) · [35 other familiar roads](https://github.com/lucronn/sdcp/actions/runs/51321707106) · [Eight unopened roads](https://github.com/lucronn/sdcp/actions/runs/51321706894)

## Eight new roads

Both drivers scored 4,424 points across the eight new layouts and crashed 23 times. Every camera frame and every control matched. Road 669952 accounted for 21 crashes per driver. Two original pairs each missed a scheduled decision, and their registered repeats completed all 599 decisions per driver. The other three games matched the release and both notebook save layouts ran all 24 cells. [Eight-road scorecards](unseen.json) · [Original attempts](first-unseen.json) · [Two paired repeats](https://github.com/lucronn/sdcp/actions/runs/51323549956) · [Other games and notebook saves](stock-results.json)

## What happened across 46 roads?

On road 680443 the new driver scored **675 and finished without a crash**. The released driver scored 259 and crashed twice. On O and 518136, where the previous experiment lost points, the new driver reproduced the release's complete camera and input histories. Across all 46 paired courses, **45 matched on every camera frame and control**. [29-second camera and score comparison](clearance.mp4#t=0.1) · [Every qualification check](qualification.json)

| Courses | Previous points | Revised points | Previous crashes | Revised crashes |
| --- | ---: | ---: | ---: | ---: |
| Three disputed roads | 1,275 | 1,691 | 3 | 1 |
| Other 35 familiar roads | 22,444 | 22,444 | 2 | 2 |
| Eight unopened roads | 4,424 | 4,424 | 23 | 23 |
| **All 46** | 28,143 | 28,559 | 28 | 26 |

All 46 scored pairs had complete native clocks. I kept the incomplete first attempts on open7, open8, new2 and repeated each of those pairs once. The other three public games matched and both save layouts ran all 24 cells. The installed source passed 737 tests and rebuilt the same frozen notebook. I selected the four-tick racer for the contest. [35 familiar courses](remaining.json) · [Eight new courses](unseen.json) · [Other games and saves](stock-results.json) · [Original captures and candidate source](https://github.com/lucronn/sdcp/releases/tag/racing-next-contact-records)

| Course with a changed result | Previous points / crashes | Revised points / crashes |
| --- | ---: | ---: |
| 680443 (holdout4) | 259 / 2 | 675 / 0 |

On new road 669952 both racers crashed 21 times in two minutes. The first crash card appeared at 5.80 seconds with 30 points. Their best life scored 32. The new car reader was never called on that run. [Camera and key archive](https://github.com/lucronn/sdcp/releases/download/racing-next-contact-records/unseen-open6.tar.zst) · [Replayed decisions](events-open6.json)
