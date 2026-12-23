# Keep scored ticks when widening a turn

On one losing road the wider driver cleared an obstacle edge and put its final tick off the scoring stripe. The released driver stayed on it. On the other losing road, both four-tick paths kept the stripe green. This trial measures the center of the stripe in the current camera and counts how many ticks each path stays within seven pixels of it. It widens a turn only when the wider path keeps at least as many scored ticks, preserves left/right order, avoids body contacts and delays the first side contact. [Original choices and camera readings](../later-up-or-right) · [Participant change](planner.patch)

## Registered comparison

Use the selected contest notebook as the control. Test the candidate on all 21 roads from the previous trial and eight new roads drawn with the fixed seed 202612231740. Alternate which driver starts. Give each driver two minutes per road. Require all 599 accepted decisions, 2,396 delivered camera frames and the actual pictured scores. Retain both original recordings and allow one paired repeat on a clock miss. [Roads](courses.json) · [Frozen notebooks](builds.json)

Require a clean finish without a lower score on each familiar road, and a longer, higher-scoring first life on the road where the release crashes 21 times. On new roads require at least the released total score, no extra crashes, and every previously clean finish. Only a passing trial advances to the remaining historical races, other games and organizer save checks before selection.
