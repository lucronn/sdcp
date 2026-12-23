# Keep the turn while widening the path

The earlier wide driver cut 23 crashes to zero on twelve familiar roads. It also gave back 27 points on seven clean roads. In its own pictures, 85 of 113 changed programs kept the same order of left and right turns. This trial keeps those directions and lets the driver move farther sideways, go up or down, or wait for a better gap. The visible car body must stay clear and the first side contact must come at least one tick later. [Earlier wide driver](../later-side-contact) · [All 113 pictured changes](../turn-timing/earlier-directions.json) · [Participant change](planner.patch)

## Native results

On the road where the released driver crashed 21 times, it scored 32. The trial finished clean with 691. On one new road the release finished clean with 671 and the trial crashed twice, scoring 270. I kept the current contest download. [Watch both roads in 24 seconds](roads.mp4) · [The separate 50 ms steering test](../delayed-right-tick)

### Thirteen familiar roads

| Road | Released points | Trial points | Released crashes | Trial crashes |
| --- | ---: | ---: | ---: | ---: |
| 669952 | 32 | 691 | 21 | 0 |
| 680443 | 675 | 684 | 0 | 0 |
| 518136 | 374 | 658 | 1 | 0 |
| 467903 | 642 | 648 | 0 | 0 |
| 539150 | 678 | 669 | 0 | 0 |
| 811068 | 665 | 671 | 0 | 0 |
| 445793 | 680 | 656 | 0 | 0 |
| 627197 | 688 | 683 | 0 | 0 |
| 817215 | 704 | 702 | 0 | 0 |
| 175214 | 384 | 696 | 1 | 0 |
| 125658 | 692 | 692 | 0 | 0 |
| 170547 | 668 | 663 | 0 | 0 |
| 629503 | 661 | 360 | 0 | 1 |
| **Total** | **7,543** | **8,473** | **23** | **1** |

### Eight new roads

| Road | Released points | Trial points | Released crashes | Trial crashes |
| --- | ---: | ---: | ---: | ---: |
| 554888 | 636 | 637 | 0 | 0 |
| 376882 | 693 | 698 | 0 | 0 |
| 137128 | 683 | 683 | 0 | 0 |
| 724794 | 671 | 270 | 0 | 2 |
| 318448 | 670 | 678 | 0 | 0 |
| 455734 | 682 | 683 | 0 | 0 |
| 455859 | 688 | 683 | 0 | 0 |
| 352618 | 660 | 656 | 0 | 0 |
| **Total** | **5,383** | **4,988** | **0** | **2** |

Each of the 42 scored games returned all 599 decisions and delivered all 2,396 camera frames. Each road score is the best pictured score in one life. The organizer supplied no raw score and saved zero. [Familiar scorecards](primary.json) · [New-road scorecards](unseen.json) · [Original Ubuntu cameras and downloadable trial](https://github.com/lucronn/sdcp/releases/tag/racing-turn-direction-trials)

The trial took 172 wider turns and declined 49 alternatives that gained clearance but changed the planned left/right sequence. Of the accepted turns, 24 only retimed the same active keys. Across the earlier wide driver's twelve games, 12 initial comparisons matched the first previously rejected turn or stayed identical throughout. [Actual camera decisions](pictured-turns.json) · [Earlier wide driver on the same roads](wide-driver.json)

On 1,801 shared requests before the two drivers diverged, the release had a median gateway round trip of 5.913 ms and the trial 5.921 ms. The trial also reproduced 746 decisions from three other public games and Hextris. The installed candidate passed 757 tests and loaded all six native helpers. [Reply clocks](reply-times.json) · [Other games](other-games.json) · [Package](package.json) · [Release decision](outcome.json)

## Registered comparison

Play thirteen familiar and eight unopened courses for two minutes each on Ubuntu. The new draws come from a fixed seed of 202612231421. Retain both original recordings in each pair. Alternate which notebook runs first. Require all 599 replies and 2,396 delivered frames and check the original photographed result cards. Allow one repeat of a pair if the first missed its clock. [Roads](courses.json) · [Frozen entrants](builds.json)

On the thirteen familiar roads require zero candidate crashes and at least the released score on each road. On 669952 require a later, higher-scoring first life and a better final result. The familiar set includes 629503, where the previous timing experiment turned a clean 661 into 360 and a crash. On new roads require the released total score or better, no additional crashes in total and retention of every clean finish. A notebook that clears these conditions still needs the remaining historical courses, native public-game checks and both organizer save layouts before selection.
