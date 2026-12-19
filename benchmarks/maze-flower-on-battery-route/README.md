# A flower on the way to a battery

On the April 24 maze the new contestant scored **10,115**, up from **7,008** for its parent and **10,030** for the installed player. It finished ten game minutes on its first life and received all **2,999 turns**. At the peak, the game showed floor 85 and 119 food. The installed contestant reached the same floor with 118 food. These are scores read from the organizer's practice game. [Original score picture](2026-04-24/pictures/bb1c5b2aec6a4f4a7e58391c4d40d0658346ac7f3002b8484b3f2632409b6288.jpg) · [Three-player comparison](april.json)

![April game picture with the player, flower and battery marked, and the charge on both routes](april-turn.png)

Both players reached floor 85 with 117 food. The trial got there 1.6 game seconds earlier and picked up its last flower at **9:58.8**, with 1.2 seconds left. [Each counter change on floor 85](april.json)

The new player and its parent made the same decisions on the first 2,435 pictures. Both then saw a flower three steps away and a battery six steps away on the same path. The parent turned left to keep two charge at the stairs. The new player turned right. In 1.2 seconds the game showed its food count rise and its charge go from 14 to 22. The two players reached the next floor with 2 and 12 charge respectively. [Picture before the turn](2026-04-24/pictures/303de0b7c53a56ef930597428a80cf4655be464009eab71063032205839f618e.jpg) · [Picture when the counter rose](2026-04-24/pictures/5cbfb7901400ba61c286ff477c9a616ac2a42606220154321e1a7bf02eefdca6.jpg)

The rule uses the current picture. It allows an existing flower-chase move when the step also advances on a shortest walk to an affordable battery. Removing the battery, putting it beyond the stairs or leaving too little charge kept the original exit protection. The regular notebook builders on Mac and Linux produced the same contestant, and all 346 existing tests passed on both. [Changed code](route.patch) · [Two recorded boards and eight refusal cases](cases.json) · [Build receipts](build.json)

On July 23 the new player scored **4,266** on floor 54. All 2,999 pictures and moves matched its parent, including the down arrow that kept two charge for the stairs on floor 49. The April rule found no flower on an affordable route to a battery there. [July score picture](2026-07-23/pictures/fd8b7ece5d68e4bfd7379f393773b310a1592427a9f2f81f2753e8c43e604cad.jpg) · [Both junctions](forks.json) · [All July moves](july.json)

The May 13 board was chosen after freezing both players and before opening its layout. Each contestant uses the usual organizer deadlines. [April and July protocol](protocol.json) · [May protocol](fresh/protocol.json) · [Completion rule for a capped Linux game](fresh/completion.json)

Run `python check.py 2026-04-24` or `python check.py 2026-07-23` with Pillow and Polars to recheck the returns, acknowledgements, original game pictures and the organizer's output. Run `python plot.py april-turn.png` with Pillow and Matplotlib to rebuild the figure.
