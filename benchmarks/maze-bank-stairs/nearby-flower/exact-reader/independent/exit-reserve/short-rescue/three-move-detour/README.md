# One maze player keeps the best scores on three practice boards

On the two previously unseen layouts, this notebook won April 11 by 851 and lost June 8 by 1,449. The installed notebook stays selected. [Original junction pictures and both score histories](fresh-boards/)

The same player has since matched three more ten-minute highs. July scored **4,266**, November **3,692** and June **9,828**. All 8,997 pictures and controls matched their earlier high-scoring runs. [Original screens and offline replays](remaining-known/)

| Board | Installed | Earlier trial | New trial | Floor at peak |
| --- | ---: | ---: | ---: | ---: |
| April 17 | 352 | 300 | **352** | 16 |
| April 24 | 10,030 | 10,320 | **10,320** | 86 |
| September 16 | 1,504 | 1,632 | **1,632** | 32 |

![Original game pictures at 352, 10,320 and 1,632 points](known-boards.png)

The same frozen notebook answered **8,997 of 8,997 controls** across three ten-minute Mac practice games, with zero control errors. It matched the installed player's pictures and moves on April 17 and the earlier trial's on April 24 and September 16. The two latter games ran concurrently in separate organizer processes. On September 16 its first life scored 216 against the installed player's 264. Its second life reached 1,632. [April 17 scorecard](april-17.json) · [April 24 scorecard](april-24.json) · [September 16 scorecard](september-16.json) · [Targets registered before play](known-boards.md)

## What changed on April 17

On floor 12 the earlier player went straight up the stairs. The new one turned right. Two seconds and five accepted keypresses later, its food count went from 15 to 16. Its first life scored 224, up from 221. Its best life reached floor 16 with 22 food for **352 points**, up from 300. [First-attempt scorecard](april-17.json)

![April 17 game picture with the two arrows and a comparison of the visible scores across six lives](april-17.png)

The installed player also scored 352. Its run and the new player's run matched on every one of the **2,999 pictures and actions** over ten minutes. On the 2,252 matching turns where the picture changed, the median time to return a move was **8.46 ms installed and 7.22 ms in the new run**. Both figures include the local relay. The practice kit reported the official score as unavailable. The scorecard reads the score visible in the game. [Original game and controls](three-move-detour-april-17.tar.xz) · [Earlier players’ games](../qualification/)

The change is one decision beside the stairs. The player can step onto empty ground if its flower model sees a possible catch within three moves and it has enough charge for a return trip. At this junction, seven charge kept the exit and eight allowed the detour. The same change kept the original decision at the first April 24 and September 16 junctions. [Original pictures and charge checks](cases.json) · [Decision rule](rules.py) · [Registration before play](protocol.md)

## Replaying every move

The live games supplied **4.16 GB** of JPEGs. Offline, the rebuilt notebook reproduced all **8,997** decisions using **74.95 MB** of JPEG input. It used the first 60 frames of each game as pictures and the next 2,939 as saved board and counter readings. These byte counts cover JPEG input only. On September 16, withholding the 51 partial board readings stopped the replay after move 483. Restoring them reproduced all 2,999 moves. [Measured input sizes](replay-measurement.json) · [Native replay receipts](native-game-replays.json) · [Original September opening pictures](september-opening-pictures.tar.xz)

Mac and Linux reproduced the same notebook, passed 373 distinct tests each, and held the installed player's outcomes across 16 starter-game attempts. All 2,384 scheduled replies arrived. The installed version stays selected through the remaining known boards and fresh-board qualification. [Four games, timings and test receipts](four-games/) · [Next known-board criteria](known-boards.md) · [Replays on the earlier players’ recordings](cross-replay.json) · [April 24 game archive](three-move-detour-april-24.tar.xz) · [September game archive](three-move-detour-september-16.tar.xz)

Run `python check.py april-17`, `python check.py april-24` or `python check.py september-16` with Pillow and Polars to verify a game. Run `python cases.py` for the photographed junctions and `python replay_measurement.py` to check the replay receipts against the original controls. To run the native navigator yourself, pass the frozen notebook and the unpacked organizer directory containing `games.json` to `python cross_replay.py --own`. [Build the frozen notebook](build.py) · [Game verifier](check.py) · [Native replay](cross_replay.py) · [Figure source](figure.py)
