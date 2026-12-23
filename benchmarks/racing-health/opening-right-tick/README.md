# What did the first right turn cost?

On practice road 669952, the selected contest racer crashed 21 times in two minutes. Its first life ended at 5.80 seconds with 30 points. The car requested a single 50 ms rightward tick at 4.80 seconds. Two blue healing squares were visible to its left. [Original practice recording and scores](../next-program-clearance#eight-new-roads) · [Issue 159](https://github.com/lucronn/sdcp/issues/159)

## Registered comparison

Run three two-minute races on the same Linux organizer layout. One uses the released notebook. The second removes that one tick. The third reverses it to the left. Each driver chooses every later action from its own participant camera. These substitutions belong only to the practice experiment.

Require the fresh control to reproduce all 599 replies and 2,396 frames from the archived release. For each changed run, check the frame, pictured input, original request, accepted four-tick program and every earlier reply. Require identical camera frames through frame 102. Frame 103 at 5.15 seconds is the first possible visible effect. Record first crash time and score, best single life and total crashes. Count the opening as improved only if it lasts longer and scores higher. Preserve all runs and allow one repeat for a case with a missed native decision. [Registered choice](choice.json) · [Frozen notebooks](builds.json)

## What changed?

All three racers crashed at 5.80 seconds with 30 points. Each crashed 21 times over two minutes and its best life scored 32. Both substituted controls changed 94 camera frames, beginning at 5.15 seconds. The last different picture appeared at 9.80 seconds. Every crash time and printed score matched the release. All 599 decisions and 2,396 camera frames were captured for each of the three runs. [Watch the three cameras](opening.mp4#t=0.1) · [Per-life scores and control receipts](results.json) · [Original Linux captures](https://github.com/lucronn/sdcp/releases/tag/racing-opening-tick-records)

At 4.80 seconds, adding one horizontal pixel to the planned car reached one orange pixel on the third tick and seven on the fourth. The original width reached zero. I tested this separately in a general driver that can replan its later replies as well. [Measured footprints](pictured-paths.json) · [Four-road comparison](https://github.com/lucronn/sdcp/actions/runs/51331101817)
