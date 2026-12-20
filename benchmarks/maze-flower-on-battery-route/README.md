# A flower on the way to a battery

I tested the same route changes in the current contest notebook. The first build answered every July turn and scored zero. Keeping the existing picture reader restored the opening moves. [Current notebook comparison](current-notebook/)

The follow-up matched the installed player on two more ten-minute maze boards. The four-game Linux circuits missed three turns in ordinary practice and four with profiling. The installed contestant kept its place. [Qualification results](qualification/)

On the April 24 maze the new contestant scored **10,115**, up from **7,008** for its parent and **10,030** for the installed player. It finished ten game minutes on its first life and received all **2,999 turns**. At the peak, the game showed floor 85 and 119 food. The installed contestant reached the same floor with 118 food. These are scores read from the organizer's practice game. [Original score picture](2026-04-24/pictures/bb1c5b2aec6a4f4a7e58391c4d40d0658346ac7f3002b8484b3f2632409b6288.jpg) · [Three-player comparison](april.json)

![April game picture with the player, flower and battery marked, and the charge on both routes](april-turn.png)

Both players reached floor 85 with 117 food. The trial got there 1.6 game seconds earlier and picked up its last flower at **9:58.8**, with 1.2 seconds left. [Each counter change on floor 85](april.json)

The new player and its parent made the same decisions on the first 2,435 pictures. Both then saw a flower three steps away and a battery six steps away on the same path. The parent turned left to keep two charge at the stairs. The new player turned right. In 1.2 seconds the game showed its food count rise and its charge go from 14 to 22. The two players reached the next floor with 2 and 12 charge respectively. [Picture before the turn](2026-04-24/pictures/303de0b7c53a56ef930597428a80cf4655be464009eab71063032205839f618e.jpg) · [Picture when the counter rose](2026-04-24/pictures/5cbfb7901400ba61c286ff477c9a616ac2a42606220154321e1a7bf02eefdca6.jpg)

The rule uses the current picture. It allows an existing flower-chase move when the step also advances on a shortest walk to an affordable battery. Removing the battery, putting it beyond the stairs or leaving too little charge kept the original exit protection. The regular notebook builders on Mac and Linux produced the same contestant, and all 346 existing tests passed on both. [Changed code](route.patch) · [Two recorded boards and eight refusal cases](cases.json) · [Build receipts](build.json)

On July 23 the new player scored **4,266** on floor 54. All 2,999 pictures and moves matched its parent, including the down arrow that kept two charge for the stairs on floor 49. The April rule found no flower on an affordable route to a battery there. [July score picture](2026-07-23/pictures/fd8b7ece5d68e4bfd7379f393773b310a1592427a9f2f81f2753e8c43e604cad.jpg) · [Both junctions](forks.json) · [All July moves](july.json)

## May 13 on two machines

I chose this board after freezing both players and before opening its layout. In the full ten-minute Mac games, the trial scored **1,700** and the installed player **1,632**. Both reached floor 34 and received all 2,999 turns. The trial collected 50 food on its best life and the installed player collected 48 on its best. [Trial score picture](fresh/mac/trial/pictures/190fa735dbbccba3b0648235b932c8d46197376a34f27e76f57f2ee9b2f26738.jpg) · [Installed score picture](fresh/mac/selected/pictures/bd504162a1771571b98124b582b6760b8577b7adb7e435e5d1bcfc3e62021451.jpg)

The first 1,101 pictures and decisions matched. With nine charge on floor 28, the players saw a flower three steps away and a battery 34 steps away. The trial went right toward the stairs and arrived on the next floor with two charge. The installed player went down, picked up the flower 0.8 seconds later and arrived with ten. Its first life scored 1,632. The trial’s first life scored 1,230 and its second reached 1,700. Both observers saved the fork’s board reading and matching JPEG hash. The retained original score pictures come from the later peaks. [Every attempt and the first different move](fresh/results.json)

On the four-core Linux VM the new player reached 3:00.85 of game time and the installed player reached 2:58.10 within the organizer’s 14-minute wall allowance. Both peaked at 782. At the last time covered by both, the trial had reached 748 and the installed player 782. The organizer recorded 896 replies on 896 delivered turns for the trial and 885 replies on 886 turns for the installed player. [Linux trial](fresh/trial/) · [Installed Linux game](fresh/selected/)

Seven scheduled turns were missing inside the trial’s observed stretch and four inside the installed player’s. All 11 followed an acknowledgement that exceeded the 150 ms window. Rendering ran at 0.232 and 0.228 game seconds per wall second. In one five-second sample per game the practice processes used 0.75 and 0.66 CPU cores, while separate Chromium processes used 2.33 and 2.25. [Window timings and original render speeds](fresh/results.json) · [Trial CPU sample](fresh/trial-cpu.json) · [Installed CPU sample](fresh/selected-cpu.json)

After both hosts finished, their selected notebook files still pointed to the registered contestant and matched its published digest. [Installed notebook check](registry.json) · [April and July protocol](protocol.json) · [May protocol](fresh/protocol.json) · [Completion rule for a capped Linux game](fresh/completion.json)

Run `python check.py` with Pillow and Polars to recheck all six trial and control runs, their acknowledgements, retained game pictures and the organizer’s output. Run `python plot.py april-turn.png` with Pillow and Matplotlib to rebuild the figure.
