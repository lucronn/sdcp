# One charge short on the April maze

The installed contest notebook played the April 17 *Blarglike* layout for ten minutes on the Mac. Its best attempt reached floor 16 with 22 food, worth **352 points**. The archived player scored 352 as well. Every one of the **2,999 pictures and moves matched**. The public organizer kit returned no raw competition score. The replay uses the score printed in the game. [Watch the 17-second score history](score-replay.mp4) · [Target registered before play](https://github.com/lucronn/sdcp/issues/33#issuecomment-7896830800)

| Attempt | Pictured high | Ending |
| --- | ---: | --- |
| 1 | 224 | Battery depleted |
| 2 | 126 | Battery depleted |
| 3 | 315 | Battery depleted |
| 4 | 140 | Battery depleted |
| 5 | 352 | Battery depleted |
| 6 | 2 | Game clock expired |

At **9:44.4**, the fifth attempt reached floor 16 with two moves of charge. The shortest walk to a battery was **three steps**. The stairs were 20 steps away. On each of the two preceding floors, the player left with the most charge it could have kept using the stationary batteries alone. It caught no moving flowers on those floors. [Peak and preceding-room calculations](results.json)

Floor 8 gives us a specific move to test. The first and fifth attempts saw the same walls, player, flowers, batteries and exit across all 600 cells. Their counters differed. In the first attempt the player went up, collected one food and left with one more charge than it entered with. On the fifth it went right, collected two food and spent eight charge. The first route took **8.8 seconds** and the second took **18.4**. The effect of choosing the first route on the fifth attempt still needs a live game. [All five floor 8 visits](results.json)

## Reproduce the checks

The verifier reads the printed date and opening walls from the original pictures, rereads every attempt's start, peak and depletion, checks the five restart acknowledgements and compares the frame hashes and controls. It also checks the organizer’s local Parquet row. The archive contains the turn log, score pictures, notebook identity and organizer receipts. [Installed player's recording](installed-april-17.tar.xz) · [Process receipt](installed-april-17.job.json) · [Archived comparison](../../maze-bank-stairs/nearby-flower/exact-reader/independent/exit-reserve/short-rescue/three-move-detour/three-move-detour-april-17.tar.xz)

From this directory, use Python with NumPy, Pillow and Polars. The second command also requires FFmpeg. The replay compresses the ten-minute score history into twelve seconds, using original saved pictures at their game times, then holds the peak picture for five seconds.

```sh
python verify.py --check
python replay.py installed-april-17.tar.xz /tmp/april-maze.mp4
```
