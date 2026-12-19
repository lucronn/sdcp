# Reading the clue before clicking the tile

On a fresh 5 × 5 board, the previous player finished Simon Tatham’s Flip in **33 moves**. The new player read the little diagrams printed on the tiles and finished the same board in **13 moves**. Its last click came 11.80 seconds after its first picture. The previous player took 32.59 seconds by the same clock. Both games ran in the VM with ordinary mouse input. [Watch the 17-second comparison](replay.mp4) · [Play the same board](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/js/flip.html#5x5c#190651)

On click 4 the player chose a tile it had never pressed. The drawing in its center showed that four squares would flip. It recorded the predicted colors of all 25 squares before moving the pointer. Two later compositor frames showed that exact board within **0.93 seconds**. [See the original tile, prediction and result](first-click.png) · [Check the clocks and source pictures](pictured-click.json)

## What changed

Each icon has a filled center for the chosen tile and outlines for its affected neighbors. The reader measures the outlines twice on a stationary board. Once observed clicks on two distinct tiles match their diagrams, it can use readable clues on untried tiles. A damaged clue leaves the player to learn from clicks. A contradictory outcome turns off the diagram reader for the episode. The puzzle planner is the same in both notebooks. On three earlier recordings the reader correctly predicted the whole-board result for 67 of 67 first visits to a tile. That was a retrospective check. [Reader](tile_toggle.py) · [Archived pictures and counts](archived.json)

## Live results

The two frozen contestants saw independently opened copies of each fresh board. The upstream game drew the board and its own move counter. A comparison of all 25 starting colors and the printed centers verifies the openings. A dash means the run ended before a final status picture. [Registered order and success criteria](protocol.json) · [Every first attempt](results.json)

| Board | Previous player, displayed moves | Diagram reader, displayed moves | Physical clicks |
| --- | ---: | ---: | --- |
| Fixed neighbors, repeat | 36 | 10 | 11 from the diagram reader |
| Random neighbors, repeat | 36 | — | 8 before the reader lost its cursor reading |
| Fixed neighbors, fresh | 33 | 13 | 33 and 13 |
| Random neighbors, fresh | — | 15 | 14 from the previous player before its input connection expired, 15 from the reader |

The fixed repeat explains why the game counter and the input log both matter. Click 10 predicted 25 lit squares. The game recorded completion in 10 moves. During the finish animation, the next input picture showed only nine lit squares and the player sent click 11. On the random repeat a stale cursor reading stopped play before the next button press. On the fresh random board the previous player's log preserves its last 14 press-and-release receipts, with no final status or release receipt. [Fixed repeat](repeat-fixed/) · [Interrupted candidate](repeat-random/) · [Interrupted previous player](new-random-parent/)

Across the four primary candidate attempts, 29 first visits had a prediction after calibration. The full board matched 27 times at the next input or final picture, differed once during the finish animation and lacked an ending picture once. Eighteen had two successive settled readings before another press. Two readings can use the same compositor frame when the game is still. On the two fresh boards, all 20 such predictions matched at the next input or final picture. [Per-game counts](results.json)

In a separately registered retry after the Linux circuit, the same frozen reader finished the interrupted random repeat in **15 moves**. The previous player had taken 36. All 12 calibrated first-use predictions matched at the next input or final picture. The harness could reread a stale cursor position before pressing, and the original eight-click interruption stays in the primary results. [Recovery protocol](recovery.json) · [Original retry](recovery-random/)

## Contest practice and selection

The four public organizer games each ran for 30 game seconds at their normal deadlines. Both machines built the same notebook and passed all 349 participant tests. The Mac trial received the same 596 pictures and returned the same 596 controls as the installed contestant.

| Host and player | Decisions | Racing points | Maze points | Cavebots continuous HUD | Flight cash |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mac, installed | 596/596 | 169 | 20 | ≥29.0 s | $540 |
| Mac, trial | 596/596 | 169 | 20 | ≥29.0 s | $540 |
| Linux, installed | 594/596 | 169 | 20 | ≥29.0 s | $550 |
| Linux, trial | 592/596 | 166 | 20 | ≥28.8 s | $550 |

Linux missed two racing turns, one maze turn and one Cavebots turn. The notebook installed on both machines stayed at `5b1da6db`. The qualification requires a clean run on both hosts, the previous pictured outcomes and all four primary puzzle completions. [Qualification and decision](qualification.json) · [Original Mac results](mac-circuit/results.json) · [Original Linux timings and missed turns](linux-circuit/results.json)

Run `python check_qualification.py` with Pillow, NumPy and Polars to recheck every game. Set `RECHECK_PUZZLE_OCR=1` with Tesseract installed to read the game counters again. `python make_replay.py --check` verifies all three panels in the pictured prediction from the original VM observations.
