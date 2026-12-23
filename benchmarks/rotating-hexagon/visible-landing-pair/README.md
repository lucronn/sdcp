# One rotation for several visible Hextris pieces

The selected notebook steers toward the closest block it can see. On the older August and October recordings, its reader found more than one approaching block in 298 and 341 decision pictures respectively. This trial checks which groups a single rotation could clear when several blocks are within one pictured block thickness of the nearest landing. It changes the original choice only when another orientation would clear more blocks. [Participant change](planner.patch) · [Targeted tests](test_landing_group.py)

Play both frozen notebooks for two minutes apiece on the familiar August and October boards and on two unopened boards, June and September. Alternate which notebook goes first. Each game should deliver all 599 decisions and 2,396 camera frames. Preserve any incomplete pair and allow one repeat for a short game clock. Read the final score from the original game screen. Require a higher combined score and no loss on either new board, and at least as many combined points on the two familiar boards. Release qualification also requires the four public opening games, both save layouts and the 46-road control corpus. [Courses and order](courses.json) · [Frozen notebooks](builds.json) · [Rebuildable package](package.json)

Hextris was created by Logan Engstrom, Garrett Finucane, Noah Moroze and Michael Yang. [Original game](https://github.com/Hextris/hextris/tree/3f4847dc8fd7dab3d1c87e6324b9159d92fbd396)

## Results

Both notebooks played all four boards on Ubuntu. The table shows the scores visible in the last delivered game picture, at 119.80 seconds. The organizer returned a null raw score and wrote zero to the practice submission in all eight games. [Original scorecards](scorecards.png) · [Practice receipts](results.json) · [Linux games](https://github.com/lucronn/sdcp/actions/runs/51386493817)

| Board | Released player | Trial player |
| --- | ---: | ---: |
| August, familiar | 2,466 | 4,915 |
| October, familiar | 1,414 | 1,100 |
| June, new | 151 | 151 |
| September, new | 2,097 | 2,097 |

August first split at **26.00 seconds**. Both players saw the same two blue blocks approaching. The released player turned right and the trial waited. At 27.60 seconds the original cameras showed 9 and 18 points respectively. The released player eventually reached Game Over. The trial was still playing at the time limit. On October the first different turn came at 24.20 seconds, and the trial finished 314 points behind. [30-second replay](landings.mp4) · [First differing turns](first-choices.json) · [Pictures used to read the early scores](score-checkpoints.json)

June gave the trial 49 decisions with pieces close enough to consider together. The original rotation was as good as any alternative at all 49. September gave it 93 such decisions. It preferred a different destination once, but the next arrow was the same. On each new board, all 599 replies and all 2,396 pictures matched across the two notebooks. The registered test required a higher score on new boards to advance. The current contest release stays selected. [Count each opportunity](activations.json) · [Registered comparison](https://github.com/lucronn/sdcp/tree/dba8de0064ef58d01e02adafb91a460b74928edf/benchmarks/rotating-hexagon/visible-landing-pair)

The trial package passed 752 tests. Replaying 46 older racing recordings with it reproduced all 26,654 control replies. The verification workflow rebuilds the notebooks, replays both players' moves against the eight original camera streams, checks the photographed score labels and repeats the racing comparison. [Rebuild and replay](verify.py) · [Recording downloads and hashes](archives.json) · [Road replay](road-history.json) · [Project issue](https://github.com/lucronn/sdcp/issues/163)
