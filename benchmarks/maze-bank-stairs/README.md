# One second left for floor 86

The first unseen October maze exposed a 220-point loss. [Shared picture, both routes and original games](qualification/)

The April maze player scored **10,320**, up from **10,115**. I tested two ways to choose between a nearby exit and staying for a refill. On floor 71 both players saw stairs one step away and a battery 17 steps away with 17 charge left. They had received **2,385 identical pictures and replies** up to that choice. [Paired controls and arrival times](results.json)

One player took the stairs. The other stayed, caught a flower and entered floor 72 with three more charge. By floor 85 the first player was **6.8 seconds ahead**. It reached floor 86 at **9:59**, picked up one more flower at **9:59.4** and finished with 120 food. The other finished on floor 85 with 119 food. Their displayed scores are floor times food. Both answered all **2,999 decisions** with zero participant errors, refusals or drops. [Early-exit game](mac-april.tar.xz) · [Last-charge game](mac-april-last-charge.tar.xz)

![The shared April game picture and the floors reached over the final forty seconds](april-stairs.png)

The reachability test differs by one comparison. The first player requires a battery to be fewer steps away than the charge left before it will keep pursuing a refill. The second counts a battery exactly that far away. Both can physically collect a battery on the final unit. The second player reproduced all 2,999 pictures and controls from the earlier 10,115-point April game. [One-line change](last-charge.patch) · [Two actual final-unit pickups](last-charge-cases.json)

## Four more moves on floor 54

The maze player faced a flower five steps away, a battery twelve steps away and stairs one step away. It had seven charge. After 2,015 identical pictures and replies, the old player went up toward the flower. The new player went left through the stairs. [Shared picture, controls and receipts](july.json)

It entered floor 54 with **six charge instead of two**. The next battery was ten steps away. Both players ran dry at **6:46** with **4,266 points**. The new player answered **2,999 of 2,999** decisions in ten minutes. The organizer returned no raw maze score and wrote 0.0 to the practice row. The 4,266 is visible on the game screen. [Original July game](july.tar.xz) · [Predecessor game](../maze-flower-on-battery-route/current-notebook/route-only/mac/2026-07-23-trial.tar.xz)

![The shared July maze picture and the charge remaining when each player entered floor 54](july-stairs.png)

The last-charge build reproduced all 2,999 July pictures and replies from the early-exit build. On the six observed moves after entering floor 54, the nearest flower's pictured position was always at least nine walking steps from the entrance. [Floor 54 distances for each move](room54.json) · [Second July game](july-last-charge.tar.xz)

## Qualification and reproduction

An early exit cost 220 points on a new October practice board. A five-line change recovered those points while keeping the April score of 10,320 and every April move. [Original qualification](qualification/) · [Revised player and both recovery games](nearby-flower/)

The Linux VM reached its wall-clock cap at 204.45 and 199.30 game seconds. It delivered all 1,022 and 996 decisions scheduled through those partial games. The full comparisons above ran on the Mac. The April score improved on a known board and July tied its existing high. The installed notebook remains `f19c42c1` on both systems. The candidates still need independent qualification. [First Linux game](april.tar.xz) · [Second Linux game](april-last-charge.tar.xz)

`python verify.py` checks all six first attempts and the references using Pillow and Polars. It reads the original score pictures, checks the Parquet rows and compares the controls. The Mac suites passed 363 and 368 tests. The Linux suites passed 352 and 357. The five additional cases cover the last-unit rule, a distant battery, direct and moving flowers, and incomplete observations. [Source patch](route.patch) · [Regression tests](test_stair_charge.py) · [July protocol](protocol.md) · [April protocol](april-protocol.md) · [Final-unit protocol](last-charge-protocol.md) · [Full April comparison](april-mac-protocol.md)
