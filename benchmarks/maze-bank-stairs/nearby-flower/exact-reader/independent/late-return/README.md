# The battery was reachable. The stairs were too far away.

The new maze player turned back after three empty moves. It reached the battery in seven steps. On the last step its charge went from three to **eight**. The next battery was twelve steps away and the stairs were eighteen. Neither player found another flower before running out on floor 13. [Original game records](november.tar.xz) · [Independent picture and receipt check](verify_run.py)

![Two original boards showing nine charge before the turn and eight after the battery pickup](return-to-battery.jpg)

On the same November 11 opening, the first **492 pictures and replies matched**. At 98.6 game seconds both players saw the same board. The parent went down and the trial went up. The parent depleted at **102.2 seconds**. The trial depleted at **104.6 seconds**. Both first lives peaked at **234 points**. The parent comparison uses the corresponding portion of its archived ten-minute game. [Registered thresholds](protocol.md) · [Parent's original game](../mac/november-trial.tar.xz) · [Measured branch](result.json)

The player still had a route out **4.4 game seconds earlier**. With nine charge and seven steps to the stairs, it went up. Its next two movement decisions had eight charge for eight steps, then seven for nine. In a later ten-minute game, a new player went right on that same picture and reached floor 52 on its first life. [Earlier choices and walking costs](result.json) · [The live exit comparison](../exit-reserve/)

The policy uses the pictured board, charge, nutrients and organizer receipts. A move counts when the receipt is accepted and the player visibly moves one tile at a cost of one charge. The four earlier pursuits that found food all kept their original fourth arrow in the archived test. [Return policy](return_walk.py) · [Five recorded departures](departures.json)

The three-minute organizer run delivered **899 of 899** scheduled turns with clean receipts. The Mac practice suite passed all 369 tests using the materialized candidate. The first-life recovery threshold failed, so the installed contestant stays selected. [Run checks](result.json) · [Suite output](mac-suite.txt)

Run `python departures.py` to reproduce the five archived forks with the extracted notebook logic. Run `python verify_run.py` with Pillow and Polars to re-read the opening walls and date, score pictures, fixed pickup, control receipts and organizer outputs.
