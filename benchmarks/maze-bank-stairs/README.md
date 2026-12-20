# Four more moves on floor 54

The maze player faced a flower five steps away, a battery twelve steps away and stairs one step away. It had seven charge. After 2,015 identical pictures and replies, the old player went up toward the flower. The new player went left through the stairs. [Shared picture, controls and receipts](july.json)

It entered floor 54 with **six charge instead of two**. The next battery was ten steps away. Both players ran dry at **6:46** with **4,266 points**. The new player answered **2,999 of 2,999** decisions in ten minutes. The organizer returned no raw maze score and wrote 0.0 to the practice row. The 4,266 is visible on the game screen. [Original July game](july.tar.xz) · [Predecessor game](../maze-flower-on-battery-route/current-notebook/route-only/mac/2026-07-23-trial.tar.xz)

![The shared July maze picture and the charge remaining when each player entered floor 54](july-stairs.png)

Two independent pickups settled a boundary case. With one charge left, the player stepped onto a battery and the game displayed six. The corrected build counts a battery at exactly the remaining walking distance as reachable. [Original turn references](last-charge-cases.json) · [One-line change](last-charge.patch)

`verify.py --july` checks the two July games from their archives using Pillow and Polars. It reads the score from the original peak JPEG, checks the Parquet row and compares every turn. The registered runs use the ordinary contest gateway. [July protocol](protocol.md) · [April protocol](april-protocol.md) · [Final-unit protocol](last-charge-protocol.md) · [Full April comparison](april-mac-protocol.md)
