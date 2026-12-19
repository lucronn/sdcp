# Remembering a move while the tiles flip

The next revision solved the 5 × 5 on the identical opening picture and finished both fresh boards. [Replay and original results](../split-grid-lines/)

The first player used 32 clicks on a 4 × 4 board and left nine squares dark. The revised player kept what it had learned during the animation and solved the same board in **18 clicks**. It solved a fresh 4 × 4 in **17**. Both games displayed “COMPLETED!” [Repeat game's message](known4/status-after.png) · [Fresh game's message](fresh4/status-after.png)

| Board | Clicks | Squares lit | Whole-board predictions correct |
| --- | ---: | ---: | ---: |
| Repeat 4 × 4 | 18 | 16 of 16 | 5 of 5 |
| Fresh 4 × 4 | 17 | 16 of 16 | 4 of 4 |
| Repeat 5 × 5 | 0 | 9 of 25 | No clicks |
| Fresh 5 × 5 | 0 | 13 of 25 | No clicks |

The player learns a tile's effect the first time it clicks it. On later clicks the host recorded what that learned effect predicted for every square, before moving the pointer. On the last fresh 4 × 4 move, five squares changed. Two screen readings confirmed all 16 predicted states **1.29 seconds** after the prediction. The player still checked the result. [Prediction and physical-input timestamps](fresh4/take1.tar.gz)

![The actual board before the last click, the recorded prediction and the actual board afterwards](forecast.png)

All nine predictions matched the observed outcomes. Five had two subsequent observations with settled tile fills before the next click or end of the run. The other four lack that timing measurement. The checks sample the area around each tile's printed icon so the middle of a flip cannot supply a settled timestamp. [Every move and its available timings](results.json) · [Rebuild the illustration](render_forecast.py)

Both 5 × 5 games stayed still. The cursor split one grid line into two visible pieces. The reader discarded the line even though only seven pixels were hidden in the middle. I supplied the board crop after the viewer locator declined it. The contestant still had to find the grid inside that crop. The previously selected contest player also waited on all four openings. These are live games of Simon Tatham's Flip, separate from the four official practice games. [Repeat crop](known5/manual-crop.json) · [Fresh crop](fresh5/manual-crop.json) · [Seeds registered before play](protocol.json)

Run `python regression.py` and `python check_outcomes.py` with NumPy and Pillow to verify the archived inputs, board readings and action receipts. Run `python ../read_status.py known4 known5 fresh4 fresh5` with Tesseract to read the game's final messages. [Frozen package identity](identity.json) · [Package and ordinary practice qualification](qualification-plan.md)

In the four ordinary Linux practice games this player received 590 of 596 scheduled observations. It showed 167 racing points, 20 maze points, at least 29 seconds on the Cavebots battle display and $540 in the flight game. Six scheduled observations were missing, with zero refused, replaced or dropped actions. [Four official game receipts](linux-circuit/results.json)

The Mac received all **596 turns** and showed 169 racing points, 20 maze points, at least 29 seconds in Cavebots and $540 in Asteroid Capitalist. Both hosts passed the 346-test suite. The revised contestant stayed out of the selected registry after stopping on both 5 × 5 games and missing six Linux turns. [Mac practice receipts](mac-circuit/results.json) · [Mac build](mac-build.json) · [Linux build](linux-build.json)
