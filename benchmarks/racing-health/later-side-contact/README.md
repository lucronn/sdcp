# Does the wider turn buy the car any time?

On road 669952 the ordinary steering program would skim an orange obstacle on its third tick. The wider turn cleared all four. On 467903 both programs touched the extra pixel on the very first tick. Going up shortened the predicted contact but could not avoid its onset. [Opening turn on 669952](../opening-right-tick/pictured-paths.json) · [Both projected paths on 467903](../opening-up-tick/pictured-turn.json)

This candidate checks the time to the first side contact for both programs. It changes a turn only when the new program earns at least one additional clear tick and its normal car body stays clear throughout the four-tick window. It uses the obstacle in the current camera, its measured movement and the controls the game has already accepted. [Exact participant change](planner.patch) · [Frozen notebooks](builds.json)

## Registered road comparison

Play twelve two-minute pairs on hosted Linux. The first four repeat roads 669952, 680443, 518136 and 467903. On 669952 require a later and higher-scoring first life, a higher best score and fewer crashes than the selected release. Require at least the released score and no more crashes on each other familiar road.

Run the eight fresh pairs regardless of the familiar result. The eight layout seeds were drawn before either candidate played them, and the camera openings must distinguish them from one another and the 46 earlier roads. Compare total best-life points, total crashes and retention of each clean finish. Require at least as many points, no more crashes and all previously clean finishes. All clocks must complete. Keep the first recordings and permit one paired repeat for a missed decision. A new selected download would also require the other 42 known roads, both save layouts and the three other stock games. [Twelve registered seeds](roads.json)

## Twelve finished roads

The new driver finished all twelve roads without crashing. The released notebook crashed 23 times. On the eight new roads the candidate scored **5,442 points against 5,159**. One new road accounted for most of the change. On 175214 the released racer crashed at 68.30 seconds with 384 points. The candidate reached 120 seconds with 694. On the seven roads the released driver already finished cleanly, the candidate scored 27 fewer points in total. [Watch the original crashes and the new finishes](roads.mp4#t=0.1) · [All eight new races](unseen.json)

| Road | Released points / crashes | Candidate points / crashes |
| --- | ---: | ---: |
| 669952 · familiar | 32 / 21 | 690 / 0 |
| 680443 · familiar | 675 / 0 | 684 / 0 |
| 518136 · familiar | 374 / 1 | 660 / 0 |
| 467903 · familiar | 642 / 0 | 632 / 0 |
| 539150 · new | 678 / 0 | 673 / 0 |
| 811068 · new | 665 / 0 | 671 / 0 |
| 445793 · new | 680 / 0 | 669 / 0 |
| 627197 · new | 688 / 0 | 682 / 0 |
| 817215 · new | 704 / 0 | 702 / 0 |
| 175214 · new | 384 / 1 | 694 / 0 |
| 125658 · new | 692 / 0 | 692 / 0 |
| 170547 · new | 668 / 0 | 659 / 0 |

Points are the best pictured score in one life. All 24 first attempts returned 599 decisions and delivered 2,396 camera frames each. On 467903 the revised car missed the familiar-road requirement by ten points. The released download stays selected. The three other public games also have a fixed-camera check. On those recorded openings the candidate returned all 447 original commands. [Familiar-road checks](primary.json) · [Selection](selection.json) · [Other games](other-games.json) · [Tested notebook, source and all twelve original pairs](https://github.com/lucronn/sdcp/releases/tag/racing-contact-time-trials)

On 175214 the first different move at 19.20 seconds delayed three right ticks by 50 ms. On 445793, where the new driver lost eleven points, the first change at 13.80 seconds replaced a right turn with a left. Its camera showed about 36% health. It spent fourteen fewer decision pictures on the green scoring stripe. The next comparison will keep the planned side of the car and allow timing changes, then measure whether it retains the crash savings and recovers points on clean roads. [First differing command, car and stripe counts for each road](first-choices.json)
