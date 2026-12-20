# Two unseen mazes, one tie and a 220-point loss

The contestant that scored 10,320 in April played two previously untested boards against the installed notebook. Each game lasted ten minutes. Scores below come from the visible game counter. [Full results and organizer records](results.json) · [Registered board draw](protocol.md)

| Practice board | Installed score | April winner's score | Turns answered by the April winner |
| --- | ---: | ---: | ---: |
| October 8 | 2,200 | 1,980 | 2,992 / 2,999 |
| February 23 | 3,905 | 3,905 | 2,999 / 2,999 |

The October players matched for **1,343 pictures and decisions**. In February, with the playing order reversed, **all 2,999 pictures and decisions matched**. Both reached floor 55 with 71 food. [October comparison](october.json) · [February candidate](mac/february-trial.tar.xz) · [February installed player](mac/february-selected.tar.xz)

At 4:28.8 the installed player moved toward a flower, picked it up and entered floor 37 with **18 charge**. The candidate took the stairs and entered with **11**. Its first life ended 6.6 seconds after that choice. It reached its best score on a later life. The installed player answered all 2,999 scheduled turns. The candidate answered 2,992 and recorded zero participant errors, refused controls or drops. [Original controls, missing frames and score pictures](october.json)

![The shared floor 36 picture and remaining charge after the first different move](october-flower.png)

Six replies accounted for the seven missing turns in October. Each crossed a 150 ms deadline. The slowest was a skip that took 513 ms and cost two turns. The ordinary game recorded timings for the whole request and reply. [Frame numbers, relay times and organizer acknowledgements](october.json)

The Mac and Linux each ran two four-game circuits, once with profiling and once without. The candidate answered **2,384 of 2,384 turns** and met the installed player's pictured outcomes on all sixteen games. The October result kept the installed notebook selected and left the reserved December 21 board unused. [All four circuits](results.json) · [Mac records](mac/) · [Linux records](linux/)

I then played October with the immediately preceding maze player. It scored **2,200** and matched **all 2,999 pictures and controls** from the installed player's game. The first change introduced by the adjacent-stairs rule was the left turn at 4:28.8. [Third game](mac/october-predecessor.tar.xz) · [Comparison of all three players](attribution.json) · [Registered diagnostic](loss-diagnostic.md)

Run `python check.py pair october` to check the two notebook identities, printed dates, opening walls, first different controls, score pictures and organizer records. A launcher argument error occurred before the organizer received any turns. The study retains that exit and the first actual games. [Launcher record](launcher-error.json)
