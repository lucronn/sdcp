# When does a dig need a new board?

I checked five recorded games to choose the test. One block from the last confirmed dig, the player usually wanted a fresh board on the second check. At longer distances it sometimes read the inventory, saw the stone count rise and went back through the same JPEG for the board.

## Reader

Compare [cleared-entry](../../falling-blocks/cleared-entry/selection.json) with [this package](package.json). Use the existing dig order and its receipt. Measure horizontal plus vertical distance in 32-pixel blocks on the normalized picture. Count frames from the click at 20 frames per second.

- One block away, use the target, notice and inventory bands alone on existing reach checks at 8, 24 and 32 frames. Keep the combined read at 16 frames. The player can still request the board on any of these checks.
- Four blocks away, on a delivered dig at 40 frames, prepare the board rows with the target and inventory. Vote on the board only if the usual checks require it.
- Keep the same response to absent or incomplete evidence. The player must use the current inventory and tile to confirm a dig.

## Checks before integration

Rebuild the two pinned notebooks, verify all seven native helpers and 102 kit files, and run both installed suites with zero skips on Mac and Ubuntu. Check 449 decisions on each of [July](../scouting-order/confirmation/archives.json), [November and August](../scouting-order/archives.json) and another 2,999 each on the full August and November recordings. Use the trial cameras in each archive. These are the five development recordings. Require the same commands and arguments as the original games, the same inventory, crops and surveys as a full normalized picture, and matching evidence between players.

Trace the reader outside timing. Count every actual native JPEG pass and every 800-pixel RGB row it returns, including second reads. Count a decision as affected when the two players use different first reads. Report early and late results together with all five runs.

Use a separate process per notebook on each short camera. Preload those original observations and start a fresh player for each timed pass. Run eight pairs per camera, with the selected notebook first in odd pairs. Time the whole player call with the thread CPU clock. For each pair number, total the three games, then calculate the percent saved relative to the previous player. Repeat for affected decisions alone. Report the median of each set of eight percentages and the overall 95th percentile per player. On each host require **at least 10% less affected CPU**, **at most 2% more total CPU**, and **fewer returned rows across all five games**.

On each host play the first two 30-second runs of 2035-12-16, salt `cave-board-clock-v1`, with the selected notebook first. Require 596 matching supplied frames, 149 matching commands, 148 clean following receipts per run, equal pictured outcomes and zero input timeouts. Retain the first evidence, including failures. A passing result qualifies the change for development. Contest selection has a separate qualification.
