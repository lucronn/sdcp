# A charge cutoff recovers June and changes three established routes

The first two June 8 notebooks disagreed at a stair with six charge remaining. The challenger took the stairs. The installed player kept looking for food. I built one isolated notebook that lets the route planner keep its move below eight charge. Eight was already the boundary for an affordable three-step flower detour in the previous notebook. The new change affects all stair overrides below that boundary. [Single-condition builder](study.py) · [Notebook identity](identity.json)

I ran both frozen notebooks against eight recorded target games. The charge cutoff reproduced **every move on five recordings**, including the installed player's 1,911-point June 8 game. It departed from three other winning routes. On April 24 it changed the move at six charge, exactly the charge at June's first disagreement. I stopped this version before live qualification. The installed notebook and the December holdout stay where they are.

| Recorded board | Pictured peak | Previous notebook, matched moves | New cutoff, matched moves |
| --- | ---: | ---: | ---: |
| April 17 | 352 | 2,999 | 2,999 |
| April 24 | 10,320 | 2,999 | 2,450 |
| September 16 | 1,632 | 2,999 | 2,999 |
| July 23 | 4,266 | 2,999 | 2,015 |
| November 11 | 3,692 | 2,999 | 2,999 |
| June 15 | 9,828 | 2,999 | 2,999 |
| April 11 | 6,402 | 2,999 | 2,397 |
| June 8 | 1,911 | 274 | 2,999 |

Each count ends at the first different reply. The score column comes from the original game's screen. Once a replay picks a different move, its eventual live score is unknown. On the recorded boards, the nearest battery was six steps away at April 24's disagreement and ten steps away at June 8's. The stairs were adjacent and the nearest flower was five steps away in both cases. [Pictured scores and first-difference evidence](results.json) · [Previous notebook's transcripts](previous.json) · [Cutoff notebook's transcripts](cutoff.json)

To reproduce the native runs, use the previous frozen notebook and the unpacked organizer directory from the fresh-board comparison.

```sh
python study.py build "$PREVIOUS_NOTEBOOK" /tmp/maze-charge-cutoff.ipynb
python study.py run previous "$PREVIOUS_NOTEBOOK" "$ORGANIZER"
python study.py run cutoff /tmp/maze-charge-cutoff.ipynb "$ORGANIZER"
python study.py audit
```
