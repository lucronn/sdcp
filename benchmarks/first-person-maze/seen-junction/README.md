# Rechecking the corridor at a junction

In February the released player twice stepped sideways, walked down a short branch and returned to the same estimated junction. Its map-guided exploration ended at 226.0 seconds. The previous player's ended at 186.2 seconds. The finish cards differed by 39.75 seconds. Both side openings had a flat end face. Immediately before turning to inspect each one, the player had seen a longer untried corridor from the same spot.

The trial keeps one just-seen view of a straight, unvisited corridor at the current junction. When the side view shows a flat end face across four neighboring rays and the straight route was at least one calibrated corridor width deeper across the central band, the player turns back to check. Both turns need acknowledgments. The returning picture must match the saved one, show central clearance and still lead to an untried edge. The side branch remains available. [Source and five regression tests](reader.patch) · [Frozen notebooks](builds.json)

## Registered comparison

Run the frozen player on the full native February, May and September clocks. Require an earlier photographed February finish and retention of the May and September finishes. Compare December, April and July, the four stock games, both contest save layouts and the installed package before selecting it. Freeze both notebooks before opening January 11, 2029. Use the standard ten-minute 1000 × 760 game and salt `corridor-junction-jan11`. Keep each first attempt. Compare the January cameras, routes and both finish cards. Record any lost finish, timing regression, missing turn or input after the result.

## Before the live comparison

In the two original February junction pictures, the side face stood about **2.88 and 2.63 passage widths** away. The previously seen corridors showed at least **4.24 and 4.14 widths** across the center. In May and September the corresponding side strips sloped away instead. The estimate comes from the wall-to-floor boundary in the original 600-pixel playfield. February's two excursions returned to their estimated junctions at 20.8 and 30.0 seconds. [Original pixels, commands and estimated positions](original-openings.json) · [Measurement](branches.py)

The candidate reproduced all **14,995 recorded decisions** from the selected notebook's other five winning courses. It changed February at 14.2 seconds. On the earlier notebook's faster February recording, it reproduced all 2,999 moves. The clean installed package passed 706 tests. [Six selected cameras](prior-cameras.json) · [Earlier February camera](previous-february.json) · [Installed source and other games](source-checks.json) · [First-attempt registration](https://github.com/lucronn/sdcp/issues/144#issuecomment-7980434729)
