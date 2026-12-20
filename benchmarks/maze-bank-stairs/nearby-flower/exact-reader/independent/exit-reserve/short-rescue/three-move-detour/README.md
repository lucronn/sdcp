# The April 17 maze player recovered 52 points

On floor 12 the earlier player went straight up the stairs. The new one turned right. Two seconds and five accepted keypresses later, its food count went from 15 to 16. Its first life scored 224, up from 221. Its best life reached floor 16 with 22 food for **352 points**, up from 300. [First-attempt scorecard](april-17.json)

![April 17 game picture with the two arrows and a comparison of the visible scores across six lives](april-17.png)

The installed player also scored 352. Its run and the new player's run matched on every one of the **2,999 pictures and actions** over ten minutes. On the 2,252 matching turns where the picture changed, the median time to return a move was **8.46 ms installed and 7.22 ms in the new run**. Both figures include the local relay. The practice kit reported the official score as unavailable. The scorecard reads the score visible in the game. [Original game and controls](three-move-detour-april-17.tar.xz) · [Earlier players’ games](../qualification/)

The change is one decision beside the stairs. The player can step onto empty ground if its flower model sees a possible catch within three moves and it has enough charge for a return trip. At this junction, seven charge kept the exit and eight allowed the detour. The same change kept the original decision at the first April 24 and September 16 junctions. [Original pictures and charge checks](cases.json) · [Decision rule](rules.py) · [Registration before play](protocol.md)

The Mac builder reproduced the frozen notebook and passed all 370 tests. Replaying the new notebook against the previously recorded April 24 game matched all 2,999 controls. The installed notebook stays selected while the new one gets its own trials on the other known boards. [Build receipt](mac-build.json) · [Replay results](cross-replay.json) · [Registered follow-up games](known-boards.md)

Run `python check.py` with Pillow and Polars to verify the game and archived control hashes. Run `python cases.py` for the photographed junctions. To repeat the native offline replay, pass the frozen notebook and the **unpacked organizer directory** containing `games.json` to `python cross_replay.py`. [Build the frozen notebook](build.py) · [Verifier](check.py) · [Native replay](cross_replay.py) · [Comparison figure](figure.py)
