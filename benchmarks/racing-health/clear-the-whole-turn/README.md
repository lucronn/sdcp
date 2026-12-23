# Clear a sustained obstacle edge

The last driver kept the scoring stripe even when its car was projected to brush the same obstacle area on two consecutive ticks. The wider turn would have cleared the entire program. Across the last 29 races this distinction applied to 72 of 122 declined turns, on 52 distinct pictures. On one road the same picture came up on 21 lives. [Earlier result](../preserve-stripe-ticks) · [General participant change](planner.patch)

The candidate gives up scored time only if an ordinary turn has consecutive side brushes and the alternative clears every tick. A body hit disqualifies a plan, and both paths must preserve the sequence of left and right turns. On the original cameras the new notebook took the fully clear turn on 669952 and kept the two isolated-graze decisions on 629503 and 724794. Its rebuilt source passed 765 installed tests, loaded six native helpers, and reproduced 746 recorded moves from three other organizer games and Hextris. [Camera choices](registered-choices.json) · [Build hashes](builds.json) · [Other games](other-games.json)

## Native results

The trial scored **691 without a crash** on the road where the release and the previous stripe driver scored **32 with 21 crashes**. On the first differing camera, both the wider choice and the two projected edge brushes appeared at 4.80 seconds. The new trajectory's first different picture followed at 5.10 seconds. [30-second replay](turn.mp4)

On 724794 it kept the earlier driver's opening but chose a fully clear turn at **47.40 seconds**, giving up three of the next four scored ticks. The first different picture arrived at 47.65. The new driver crashed at **108.10 seconds** and scored **610**. The previous stripe driver had scored **676** cleanly. On 629503 and 518136 the candidate reproduced the previous stripe driver's entire recorded control and camera histories. [First differing controls and pictures](outcome.json) · [All photographed decisions](native-contacts.json)

Against the selected notebook, the trial gained **621 points** and prevented **20 crashes** across four familiar roads. All eight unopened roads stayed clean for both drivers. The trial scored **5,408** against **5,426**. It missed the familiar clean-finish and new-road score requirements. The current contest download stays selected.

### When the road looked the same again

On 724794 the two cars first separated after the reply at 47.40 seconds. The 512 × 448 area below the scoreboard became pixel-identical again from **57.15 through 87.20 seconds**, a run of **602 original camera frames**. The full 640 × 640 pictures matched in 236 of those frames. All differing RGB pixels in the other 366 fell within the 66 × 34 score display area. The first 149 decisions in this shared stretch matched. The drivers next chose different keys at **87.00 seconds** while the road and car still matched. Their roads separated at 87.25. The later difference is a separate turn to test before attributing the crash to the one at 47.40. [Watch the 18-second replay](rejoin.mp4) · [Bounds, choices and complete intervals on all four familiar courses](playfield-rejoin.json)

### Four familiar roads

| Road | Selected | Earlier wider turn | Previous stripe rule | Clear repeated contact |
| --- | ---: | ---: | ---: | ---: |
| 669952 | 32 / 21 | 691 / 0 | 32 / 21 | 691 / 0 |
| 629503 | 661 / 0 | 360 / 1 | 665 / 0 | 665 / 0 |
| 724794 | 671 / 0 | 270 / 2 | 676 / 0 | 610 / 1 |
| 518136 | 374 / 1 | 658 / 0 | 393 / 1 | 393 / 1 |

### Eight unopened roads

| Road | Selected | Clear repeated contact |
| --- | ---: | ---: |
| 150715 | 681 / 0 | 681 / 0 |
| 290568 | 688 / 0 | 677 / 0 |
| 900208 | 679 / 0 | 678 / 0 |
| 384891 | 670 / 0 | 663 / 0 |
| 546158 | 675 / 0 | 677 / 0 |
| 291825 | 682 / 0 | 684 / 0 |
| 266231 | 671 / 0 | 669 / 0 |
| 925868 | 680 / 0 | 679 / 0 |
| **Total** | **5,426 / 0** | **5,408 / 0** |

Each table cell gives best pictured points in one life / crashes in two minutes. The official public kit supplies no raw score and saves zero. [Familiar pictures and clocks](primary.json) · [New-road pictures and clocks](unseen.json) · [Download the recorded races](https://github.com/lucronn/sdcp/releases/tag/racing-sustained-edge-trials)

On the new trial's own cameras it compared 73 pairs of turns. It took a fully clear path that gave up scored time 19 times on 10 roads. On 1,059 identical requests before divergence, the gateway's median round trip was 6.443 ms for the release and 6.485 ms for the trial. [Every eligible program](native-contacts.json) · [All previous stripe comparisons](earlier-contacts.json) · [Gateway timings](reply-times.json) · [Qualification](outcome.json)

## Registered comparison

Give the selected contest notebook and the trial two minutes on four familiar roads. Three separate the two previous drivers. The fourth, 518136, checks whether the candidate also rescues the other familiar road where preserving the stripe still crashed. Draw eight unopened courses with seed 202612230480. Alternate which notebook starts. Require 599 accepted decisions, 2,396 camera frames, original score pictures, and the registered course layout. Permit one paired repeat for an incomplete clock and retain both originals. [Twelve courses](courses.json) · [Source package](package.json)

Require all four familiar finishes clean without a lower pictured score. On 669952 require a longer first life with more points. On the eight new roads require at least the release's total points, no additional crashes, and no lost clean finish. Only a candidate passing both groups can advance to the remaining familiar courses, other public games and organizer save checks before selection.
