# Reading the maze under “+5 Battery”

The selected reader now verifies the tile for as long as the lettering remains visible. The prolonged pickup test and final installation are in [Reading the floor while the player stands still](standing-text).

The maze draws pickup messages across the board. In a March game, white letters crossed an empty tile and pushed its wall-color reading from 39 to 71. The wall cutoff is 65. When the message cleared, the reading went back to 39. [See the three original pictures](../maze-adjacent-batteries/pickup-message.png)

The new reader checks what changed on the screen. It needs two earlier floor readings, a pictured resource gain, bright strokes across several neighboring tiles, and an exposed part of the tile that still matches the earlier floor. It drops the comparison on a broken input receipt, a different room or a changed viewport. The later picture is used only to grade the decision. [Reader patch](reader.patch) · [Real-picture and uncertainty tests](test_terrain.py)

## What changed in play

| Two-minute organizer practice | Previous peak | New peak | Corrections used by the new agent | Decisions per run |
| --- | ---: | ---: | ---: | ---: |
| March 11 | 384 | 384 | 8 across 3 messages | 599 |
| June 21 | 312 | 312 | 0 | 599 |

All 2,396 scheduled decisions arrived in the four Mac games. The maze board and HUD were readable together on 2,326. Each corrected tile in March matched an earlier floor tile pixel for pixel after the message cleared. The candidate preserved the current resource readings and room transitions. The June games produced the same 599 pictures and moves. The scores in the table come from the visible HUD. The organizer's local score file returned zero in all four runs. [Per-turn results and source-verified scores](results.json)

In March, the first different move was at 64.8 seconds. Both agents saw the same picture on floor 7. The previous agent waited. The new one moved right, reached floor 8 at 68.0 seconds instead of 68.2, and reached the same peak 0.2 seconds sooner. Some later pictures and actions differed. Two dates establish what happened in these games.

I also reran the earlier battery experiment's pickup check. It had verified two of three attempted pickups. With the tile corrected, the original check verifies the third as well. It confirms the issued left arrow, arrival on the battery, and charge increasing from 37 to 42. The earlier experiment's routing policy was a different notebook. [Original battery experiment](../maze-adjacent-batteries) · [Check the corrected pickup](check.py)

The March 12 layout produced six more corrections over 449 turns. For the last two, the player took the stairs before the message cleared. I replayed the first 407 pictures and moves identically, waited at the same pickup, and then moved one square within floor 7. Both covered pictures matched the original. After the in-room step, the entire tile matched its earlier floor pixels. The wait also exposed an eight-turn timeout in the first reader. The message can remain visible past that limit. [Separate stair replay](exit-actions.json) · [Independent picture check](check_exit.py)

## Installed readers

The first notebook in this study has SHA-256 `c28bce2d8ea53a4187b0765ff13228df6e0a56813342bf2a4c5e0a0c9a30f7d7`. Both machines use the same participant. The Mac builds it from the editable source. The Linux VM keeps its own practice runner and loads the selected notebook through its normal registry. I added the optional maze recorder to that runner. With `--maze-motion`, it keeps a short buffer and writes original JPEGs around a correction. In the 45-second Mac run that took **2.78 MB for six JPEGs**. All distinct JPEGs delivered during that run totaled 84.47 MB. [First Mac selection](mac-selection.json) · [First Linux selection](linux-selection.json) · [Installed runs](installed.json)

A preliminary two-minute Linux run reached 96.55 game seconds and a pictured score of 260 before the practice wall-clock allowance expired. It delivered 475 decisions and missed seven scheduled pictures before it stopped. The round trips immediately before those gaps took 153–205 ms. Two of the decisions took under 0.2 ms inside the agent. The VM also ran regression tests during part of that preliminary run. The full paired scores above are from the Mac. [Original Linux turns and clocks](linux-trial.json.gz) · [Linux timing investigation](https://github.com/lucronn/sdcp/issues/22)

The installed Linux run finished 45 game seconds, delivered 220 of 224 decisions and recovered the two covered readings from its own six saved JPEGs. One decision used 803 ms of agent CPU and four scheduled turns went by. I recovered the exact 465,919-byte JPEG in a fresh Linux game. That time the agent used 24 ms. Its preceding picture and returned arrow were different. The cause of the original stall is still open. The selected notebook also finished 30 seconds in each of the four organizer games on the Mac, with all 596 scheduled decisions. [Exact-picture timing comparison](stall.json) · [Independent stage clocks](stage-clocks.json.gz) · [Four-game records](mac-circuit.json.gz)

## Reproduction

The compressed journals contain every turn, the received JPEG hash, the raw board, the independent observer's eligibility, the action and receipt, and any terrain correction. The participant logged its own corrections separately inside the loaded notebook. The packer replays every original JPEG and checks both logs before writing a journal. The repository retains complete JPEGs for the published correction windows, sample room transitions and score peaks. Some identical pictures already live with the earlier battery experiment. The microsecond timings in the results cover only the extra terrain check during offline replay. [Practice and capture scripts](reproduce) · [Notebook and recorder hashes](identity.json)

With Python and Pillow installed, run these commands from the repository root.

```sh
python benchmarks/maze-pickup-text/test_terrain.py
python benchmarks/maze-pickup-text/check.py
python benchmarks/maze-pickup-text/check_installed.py
python benchmarks/maze-pickup-text/check_stall.py
```
