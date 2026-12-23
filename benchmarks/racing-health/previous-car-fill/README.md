# What did the car look like before impact?

The missing-car reader recovered the two fatal approaches on road 680443 and lost one point each on T and 600198. Just before its first changed move on T and 600198, the previous clear picture showed a full car. On both original problem-road approaches it showed ten of thirteen fill rows. Orange can cover the fill and make a healthy car appear nearly empty. [Six-road missing-car experiment](../post-impact-reacquisition)

This candidate keeps the selected driver's behavior if the last grid point showed a full car and the car now disappears. When a previously damaged car goes missing, the visible sides and colored rows of the current image can still provide a position and a lower bound on fill. It makes every decision from the participant camera and its own accepted keys. [Source change](planner.patch) · [Frozen notebook identities](builds.json)

## Registered comparison

Play complete two-minute Linux pairs on 680443, 600198, Z3, S, T and V. Require a higher best-life score and fewer crashes on 680443, and a score at least as high with no extra crashes on every other road. If successful, play the unchanged notebooks on all 24 other known courses and eight unopened ones. Require no score or crash regression on any known course, no decrease in the combined best-life scores of the eight unopened courses, no increase in their combined crashes, and no loss of a previously crash-free finish there. Check the three other stock games, 733 installed tests, notebook identity and both save layouts. Retain every original attempt. Permit one paired repeat exclusively for an incomplete native clock.

## Registered broader qualification

The racer scored **676 against 259** on road 680443 and finished without either of the release's two crashes. The other five courses tied on points and crashes, including T at 662 and 600198 at 441. Every run received all 599 decisions. [Six paired results](primary.json) · [Original Linux jobs](https://github.com/lucronn/sdcp/actions/runs/51312471734)

On T and 600198, all the accepted controls and all 2,396 recorded camera frames matched the released driver's race. On 680443 the first different request came at 44.80 seconds. Across all 30 archived roads the candidate would change 12 of 17,070 decisions on the old racer's pictures. That count measures the change in controls on a fixed history. Fresh races measure where those changes take the car. [29-second replay](prior-fill.mp4#t=0.1) · [Recorded decisions on 30 roads](prior-decisions.json) · [Vehicle readings on 680443](events-holdout4.json)

The first stage passed. Run the same frozen candidate on the remaining 24 previously played courses. None may lose points or gain crashes. Play another eight unopened roads from Python Random(680443).sample(range(100000,1000000),8), with seeds 471357, 147400, 476381, 337069, 518136, 179636, 127879, 521789. Their opening camera fingerprints must be distinct and different from all 30 earlier roads. Require no loss in combined best-life scores, no extra total crashes and no loss of a crash-free finish in that group. Retain the first complete paired clock, or repeat an incomplete pair once. Selection also requires matching other stock games, both save layouts and the installed tests.

## Where the extra crash came from

On new road 518136 both cars crashed at 51.10 seconds. Their first 391 decisions matched. At 78.40 seconds the camera reader found the car beneath the debris with seven of its thirteen fill rows visible. The previous racer sent no new keys. The revised racer waited 50 ms and pressed up for 150 ms. Their pictures first differed at 78.70 seconds. The revision crashed again at 92.05 seconds and scored 267 against 374. On familiar road O it also lost three points, 639 against 642. [Watch the 18-second replay](unseen-road.mp4#t=0.1) · [Recovered car reading](events-fresh5.json) · [Original new roads](first-unseen.json) · [Original familiar roads](first-remaining.json)

## What happened across all 38 roads?

Adding the best score from each road gave **24,031** for the revised racer and **23,719** for the previous release. It scored higher on 4 roads, tied 32, and lost 2. It made up more on the original problem road than it lost on the new course. The registered comparison required the eight previously unplayed roads to hold up on their own. Seven tied. On road 518136 it lost 107 points and crashed once more. I kept the camera-horizon notebook. [Selected notebook](https://github.com/lucronn/sdcp/releases/tag/camera-horizon-racer) · [Qualification](qualification.json)

| Courses | Previous points | Revised points | Previous crashes | Revised crashes |
| --- | ---: | ---: | ---: | ---: |
| First six roads | 3,363 | 3,780 | 3 | 1 |
| Other 24 familiar roads | 15,246 | 15,248 | 0 | 0 |
| Eight previously unplayed roads | 5,110 | 5,003 | 2 | 3 |
| **All 38** | 23,719 | 24,031 | 5 | 4 |

The clock missed two decisions in the revised racer's first run on W and another two on the third new road. I kept both original pairs and replayed both notebooks once on each course. All 38 scored pairs have complete clocks. The three other public games matched, and the notebook finished all 24 cells in both save layouts. The packaged source passed 733 tests and rebuilt the frozen notebook byte for byte. [24 familiar roads](remaining.json) · [Eight new roads](unseen.json) · [Other games and saves](stock-results.json) · [Every original recording and the trial notebook](https://github.com/lucronn/sdcp/releases/tag/racing-prior-fill-records)

The next experiment can isolate the up-key sequence at 78.40 seconds on 518136. Exchange just that reply between the two drivers, match the cameras through the first possible effect, then let each driver finish the race.
