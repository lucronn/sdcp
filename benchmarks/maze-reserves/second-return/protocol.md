# Is the second walk worth it?

On the [battery detour](../station-approach/protocol.md) my player stepped up, down, up and down. The counter went from 15 to 11. It reached floor 24 with three charge. The nearest battery was four moves away. The second trip was an expensive way to visit the same square.

I used that Mac recording to design this test. The installed player changes its first choice on the picture at 201.4 seconds. It heads down toward the stairs instead of back up. The [patch](second.patch) checks the last three paid positions for a return to the same spot. It leaves nearby flowers and supplies alone. It only starts following the exit when going back again would drop the estimated charge at the stairs from four or more to under four. The estimate counts visible batteries and gives no credit for catching a flower. The next move needs another picture.

- Run the first four minutes of the December 6, 2035 practice maze on Ubuntu once with the [new player](candidate.json). Check all 102 organizer files and the installed [package](package.json), including the notebook and source digests.
- Use the original Ubuntu detour for the comparison. Require the same seed and opening, 1,006 matching commands and identical pictures through frame 4,028. Expect Up to change to Down. Require 1,199 decisions with 1,198 subsequent receipts. Replay each run from its own camera and check paid movements from the earlier detour through depletion or the end of the clock.
- Check the earlier Mac detour up to the first new decision, then all 3,597 decisions on the original December 3–5 cameras. Keep Mac and Ubuntu image comparisons separate.
- To test fresh boards, the trial must pass those checks, beat both earlier scores of 1,032 and reach at least floor 25. This is a known board. Keep the [selected release](../harvest-step/selection.json) in place.
