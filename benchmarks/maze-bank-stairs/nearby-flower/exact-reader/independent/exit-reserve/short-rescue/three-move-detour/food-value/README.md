# One notebook matched both live maze targets

## One win and one tie on independent boards

| First attempts | Installed | Challenger | Difference |
| --- | ---: | ---: | ---: |
| December 11 | 1,260 | 1,260 | 0 |
| June 19 | 4,134 | **4,872** | **+738** |

Both notebooks answered all 2,999 scheduled turns in each of their four ten-minute games. On December 11 every picture and move matched. June 19 first split after 1,873 identical turns. On floor 53 the installed player went left. The challenger went down, picked up food, and reached floor 58. The two drawn openings had distinct wall layouts, and both differed from all eight exposed boards. [December receipts](december-11.json) · [June receipts and first different move](june-19.json)

![Independent maze score histories and pictures from the original organizer runs](independent-scores.png)

In two live ten-minute organizer games, the new player kept the April gain and recovered **1,449 points** lost in June. It delivered all **5,998 controls**. Every picture and move matched the stronger earlier game for that date.

| Practice board | Installed player | Earlier trial | New trial |
| --- | ---: | ---: | ---: |
| April 11 | 5,551 | 6,402 | **6,402** |
| June 8 | 1,911 | 462 | **1,911** |

![Original peak screens and scores for three notebooks on the two exposed boards](live-scores.png)

The maze score is floor times food. On floor 11 with 10 food, the stairs earn 10 points. Catching another flower earns 11. The earlier trial forced the stairs. With little charge left, the new rule lets the route planner keep its move when the flower is worth more. The same calculation on April 24 favors the stairs by 96 points to 72. The notebook reads the counters on screen. A flower can still get away. [Source change and rebuild](study.py) · [Registered thresholds](protocol.md)

June's winning score came late, at 9:23.6. The first life peaked at 110. April reached 6,402 at eight minutes on the first life. The verifier rereads the peak JPEGs, checks the dated opening walls, and matches each organizer receipt to the action. [April scorecard](april-11.json) · [June scorecard](june-08.json) · [First April game](april-11-priced.tar.xz) · [First June game](june-08-priced.tar.xz)

Before live play, the notebook reproduced all **23,992 controls** across eight exposed recordings. The earlier trial matched seven and a charge-only cutoff matched five. Both Mac and Linux rebuilt this notebook and passed the same 370 generalist tests, three historical flower tests and two new boundary tests. [Eight-game replay](results.json) · [Charge-only trial](../low-charge/) · [Mac build](mac-suite.json) · [Linux build](linux-suite.json)

December 11 and June 19 were drawn from the commit that froze the challenger. Neither date appeared in the 359 stored practice receipts checked on each host. Each notebook played its first ten-minute game on both dates. [Draw and play order](protocol.md#independent-comparisons)

The new image archive cut the Mac time to replay and verify the first 60 moves from **1.12 s to 0.62 s** on December 11 and **1.00 s to 0.53 s** on June 19. The recorded players reproduced all 11,996 moves in the four complete games. [Timings, originals and full-game replays](opening-storage.md)

## Four starter games on two hosts

Mac and Linux each played Off Line, Blarglike, Cavebots and Asteroid Capitalist twice. Every game returned **149 of 149 controls**. Each race scored 169 and each maze scored 20. Cavebots paid for two buildings and stayed in battle for 29.0 observed seconds. The flight game's final cash was $540 on Mac and $550 on Linux. All four circuits held their same-host targets. The verifier rereads the original pictures and checks every organizer acknowledgement. [Results and measured CPU times](circuits.json) · [Mac recordings](mac/) · [Linux recordings](linux/)
