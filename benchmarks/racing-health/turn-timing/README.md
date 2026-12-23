# Can the racer steer the same way and change only the timing?

On one earlier road a 50 ms delay let a driver take the same three steps to the right. On another road it switched from right to left and lost eleven points. This entrant keeps every active key, in order, and tries different places to put the idle ticks. It changes the timing only if the camera shows more time before an obstacle grazes the side of the car and the body stays clear. Among equal improvements it moves the keypresses as little as possible. [Previous twelve races](../later-side-contact#twelve-finished-roads) · [Participant change](planner.patch)

## Registered comparison

On the earlier twelve release recordings, the timing change found 15 opportunities in 7,188 decisions. On road 175214 it bought four obstacle-free ticks by delaying the three right movements. On 445793 it retained the original turn where the first-contact driver had switched sides. On 669952 and 518136 the original footage contained no eligible timing change. [All earlier pictures and choices](original-turns.json) · [743 installed tests and six native helpers](package.json)

Play the selected release and this notebook for two minutes on twelve familiar roads and eight new ones. Freeze every seed and both notebooks before native play. Check all 599 scheduled decisions and 2,396 delivered camera frames. Keep missed decisions and allow one paired repeat. The new layouts must show distinct camera openings unseen on the preceding 54 roads. [Twenty seeds](courses.json) · [Notebook identities](builds.json)

On familiar roads require zero candidate crashes and at least the released score on each road. On 669952 also require a later and higher-scoring first life, a higher best score and fewer crashes. Check the three roads the previous candidate rescued and the combined score on the seven originally clean roads from its eight-road test. On the eight new roads require at least the released total score, no more crashes and retention of every previously clean finish. Race the new roads whatever the familiar outcome. Qualification for a new download also requires the other 42 historical courses, both save paths and the other three games.

## What happened in the twenty pairs

The two drivers finished the twelve familiar races on **6,882 versus 6,879 points**, with **23 crashes each**. On road 175214 delaying the first three rightward steps by 50 ms bought time on that picture. Both cars later crashed and scored 384. On the seven roads where the previous wide driver gave back 27 points, the timing trial gave back three. It also lost all three of the wide driver's saved finishes. [Watch the same turn and the later crash](turns.mp4#t=0.1) · [Twelve familiar scorecards](primary.json)

On eight new roads the released car scored **4,240 with 17 crashes**. The timing trial scored **3,936 with 19**. Road 629503 accounted for 301 of the 304 lost points. The first different move on that road delayed one rightward step by 50 ms. The trial crashed at 57.10 seconds and finished on 360 points. The release scored 661 and stayed clean. All 40 original clocks returned 599 decisions and 2,396 camera pictures. [Eight new scorecards](unseen.json) · [First differing requests](first-choices.json)

| Road | Group | Released points / crashes | Timing trial points / crashes |
| --- | --- | ---: | ---: |
| 669952 | Familiar | 32 / 21 | 32 / 21 |
| 680443 | Familiar | 675 / 0 | 675 / 0 |
| 518136 | Familiar | 374 / 1 | 374 / 1 |
| 467903 | Familiar | 642 / 0 | 642 / 0 |
| 539150 | Familiar | 678 / 0 | 678 / 0 |
| 811068 | Familiar | 665 / 0 | 665 / 0 |
| 445793 | Familiar | 680 / 0 | 675 / 0 |
| 627197 | Familiar | 688 / 0 | 687 / 0 |
| 817215 | Familiar | 704 / 0 | 704 / 0 |
| 175214 | Familiar | 384 / 1 | 384 / 1 |
| 125658 | Familiar | 692 / 0 | 695 / 0 |
| 170547 | Familiar | 668 / 0 | 668 / 0 |
| 703634 | New | 665 / 0 | 662 / 0 |
| 182145 | New | 83 / 11 | 83 / 12 |
| 629503 | New | 661 / 0 | 360 / 1 |
| 225262 | New | 112 / 6 | 112 / 6 |
| 661051 | New | 668 / 0 | 668 / 0 |
| 113799 | New | 688 / 0 | 688 / 0 |
| 101566 | New | 663 / 0 | 663 / 0 |
| 311883 | New | 700 / 0 | 700 / 0 |

The gateway's median round trip on 5,727 identical requests before divergence was 6.280 ms for the release and 6.279 ms for the trial. Their 95th percentiles were 8.137 and 8.147 ms. On the other three stock games the actual trial source reproduced all 447 commands from the original recordings. Both road groups missed their qualification thresholds. The contest download stays on the existing release. [Reply clocks](reply-times.json) · [Three recorded game openings](other-games.json) · [Selection](outcome.json) · [Experimental notebook and twenty original pairs](https://github.com/lucronn/sdcp/releases/tag/racing-turn-timing-trials)

The earlier wide driver kept the original left/right direction on 85 of its 113 changed turns. That includes the opening changes on all three roads it rescued. It reversed direction on the fresh course where it lost eleven points. Those are observations from the prior recordings. They identify which turns a same-direction rule would retain. [Every widened turn on the earlier twelve cameras](earlier-directions.json)
