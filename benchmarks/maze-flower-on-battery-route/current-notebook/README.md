# A maze player that answered every turn and scored zero

![Two original frames at the same game time, showing the selected player on floor 49 and the failed candidate on floor 1.](first-build.png)

I rebuilt an older maze policy inside the current contest notebook. On the July 23 board the selected player scored **3,577** and reached floor 49. The first build of the new player received **2,999** turns in ten minutes. Its opening key worked. The next **2,998** callbacks raised an import error, and the organizer accepted a skip each time. The last picture still showed floor 1, full charge and zero points. [Selected game](mac/2026-07-23-selected.tar.xz) · [Failed game](mac/2026-07-23-trial.tar.xz)

The older policy brought along a picture reader that calls `MazeBoardFilter`, a class missing from the selected notebook’s JPEG module. The build passed all 361 Mac tests and 350 Linux tests. Tests on two already-decoded maze boards also produced the expected moves. The import failed when the player received a real JPEG. [Build comparison](identity.json) · [Mac suite](mac/suite.txt) · [Linux suite](linux/suite.txt) · [Two board cases and eight refusals](mac/board-cases.json)

I replayed the first 16 actual pictures, ending at the selected player’s first arrow. The first build raised 15 import errors. Keeping the selected picture reader and changing only six route-decision definitions reproduced all 16 selected actions. The separate release test plays the corrected notebook through the organizer. [Opening pictures](route-only/opening.tar.xz) · [Failed callbacks](route-only/opening-failed.json) · [Corrected callbacks](route-only/opening-corrected.json) · [Corrected player](route-only/)

Each four-game run on Mac and Linux delivered all 596 turns. In every run the first build raised an error on 148 of its 149 maze turns and scored zero. I then ran the selected notebook once on the same Linux machine with timing enabled. It answered all 596 turns, scored 20 in the short maze and raised zero callback errors. [Linux control game](linux/selected-control/profiled.tar.xz) · [All first-attempt results](results.json)

The verifier joins notebook identities, organizer rows, action acknowledgements and original JPEGs. For the failed game, the standard recorder had no validated peak. The verifier reads all 17 distinct pictures directly and finds readable counters on 2,984 turns. [First-attempt protocol](protocol.md) · [Verifier](check.py) · [Issue 35](https://github.com/lucronn/sdcp/issues/35)
