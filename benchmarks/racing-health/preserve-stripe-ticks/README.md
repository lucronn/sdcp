# Keep scored ticks when widening a turn

On one losing road the wider driver cleared an obstacle edge and put its final tick off the scoring stripe. The released driver stayed on it. On the other losing road, both four-tick paths kept the stripe green. This trial measures the center of the stripe in the current camera and counts how many ticks each path stays within seven pixels of it. It widens a turn only when the wider path keeps at least as many scored ticks, preserves left/right order, avoids body contacts and delays the first side contact. [Original choices and camera readings](../later-up-or-right) · [Participant change](planner.patch)

## Native results

The new driver finished both roads that had beaten the previous wider driver. It scored **665 instead of 360** on 629503 and **676 instead of 270** on 724794. On the eight new roads it gained **101 points**, with one fewer crash. [26-second comparison](stripe.mp4)

On 669952 it scored **32 with 21 crashes**, matching every one of the selected driver's 2,396 pictures. The previous wider driver had scored **691** cleanly. Its first different turn at 4.80 seconds bought two extra ticks before the projected side contact and spent two fewer ticks on the stripe. The new rule rejected that turn on the exact same picture in 21 lives. Twenty crashes followed 1.00 seconds later and one followed 1.05 seconds later. The rule also lowered the score on six other familiar roads. The existing contest download remains selected. [First steering difference and all repeated pictures](same-road.json) · [Every native job](https://github.com/lucronn/sdcp/actions/runs/51363014102)

### 21 familiar roads

| Road | Released points | Previous wider points | Stripe trial points | Released crashes | Previous wider crashes | Stripe trial crashes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 669952 | 32 | 691 | 32 | 21 | 0 | 21 |
| 680443 | 675 | 684 | 675 | 0 | 0 | 0 |
| 518136 | 374 | 658 | 393 | 1 | 0 | 1 |
| 467903 | 642 | 648 | 647 | 0 | 0 | 0 |
| 539150 | 678 | 669 | 679 | 0 | 0 | 0 |
| 811068 | 665 | 671 | 666 | 0 | 0 | 0 |
| 445793 | 680 | 656 | 680 | 0 | 0 | 0 |
| 627197 | 688 | 683 | 686 | 0 | 0 | 0 |
| 817215 | 704 | 702 | 703 | 0 | 0 | 0 |
| 175214 | 384 | 696 | 697 | 1 | 0 | 0 |
| 125658 | 692 | 692 | 679 | 0 | 0 | 0 |
| 170547 | 668 | 663 | 668 | 0 | 0 | 0 |
| 629503 | 661 | 360 | 665 | 0 | 1 | 0 |
| 554888 | 636 | 637 | 633 | 0 | 0 | 0 |
| 376882 | 693 | 698 | 693 | 0 | 0 | 0 |
| 137128 | 683 | 683 | 682 | 0 | 0 | 0 |
| 724794 | 671 | 270 | 676 | 0 | 2 | 0 |
| 318448 | 670 | 678 | 668 | 0 | 0 | 0 |
| 455734 | 682 | 683 | 686 | 0 | 0 | 0 |
| 455859 | 688 | 683 | 689 | 0 | 0 | 0 |
| 352618 | 660 | 656 | 662 | 0 | 0 | 0 |
| **Total** | **12,926** | **13,461** | **13,259** | **23** | **3** | **22** |

### Eight new roads

| Road | Released points | Stripe trial points | Released crashes | Stripe trial crashes |
| --- | ---: | ---: | ---: | ---: |
| 102266 | 657 | 660 | 0 | 0 |
| 749940 | 324 | 324 | 2 | 2 |
| 821643 | 671 | 674 | 0 | 0 |
| 594347 | 662 | 664 | 0 | 0 |
| 224215 | 584 | 584 | 1 | 1 |
| 663791 | 659 | 666 | 0 | 0 |
| 623329 | 595 | 668 | 1 | 0 |
| 552432 | 655 | 668 | 0 | 0 |
| **Total** | **4,807** | **4,908** | **4** | **3** |

The trial kept 84 wider turns and declined 122 that would have cost time on the stripe. In 795 readable follow-up frames, its projected on/off-stripe position agreed with the actual green or purple stripe 790 times. There were 29 missing or unreadable ticks. [Every compared program and subsequent camera](stripe-decisions.json)

On 5,135 identical requests up to the first divergence, median round-trip time was 6.142 ms for the release and 6.225 ms for the new driver. The candidate also reproduced all 746 recorded decisions in three other public games and Hextris. Its installed source passed 760 tests and loaded six native helpers. [Reply clocks](reply-times.json) · [Other games](other-games.json) · [Rebuilt package](package.json)

Points are the best score shown in one life on each road. The organizer returned no raw scores and wrote zero. [Familiar scores and clocks](primary.json) · [New-road scores and clocks](unseen.json) · [Original cameras and candidate](https://github.com/lucronn/sdcp/releases/tag/racing-preserve-stripe-trials) · [Qualification](outcome.json)

## Registered comparison

Use the selected contest notebook as the control. Test the candidate on all 21 roads from the previous trial and eight new roads drawn with the fixed seed 202612231740. Alternate which driver starts. Give each driver two minutes per road. Require all 599 accepted decisions, 2,396 delivered camera frames and the actual pictured scores. Retain both original recordings and allow one paired repeat on a clock miss. [Roads](courses.json) · [Frozen notebooks](builds.json)

Require a clean finish without a lower score on each familiar road, and a longer, higher-scoring first life on the road where the release crashes 21 times. On new roads require at least the released total score, no extra crashes, and every previously clean finish. Only a passing trial advances to the remaining historical races, other games and organizer save checks before selection.
