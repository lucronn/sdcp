At 48 seconds in the [recorded Tetris trial](../preview/), the falling piece was one column from its destination. The notebook had sent five left presses. The game had acknowledged all five, but the piece had moved only four columns. The notebook sent a sixth. I’m testing whether waiting one turn for the missing shift helps.

I froze four notebooks before starting. The two revisions change only horizontal input timing.

| Placement planner | Original notebook SHA-256 | With input timing SHA-256 |
| --- | --- | --- |
| Current piece | `0bbab79b92aa144d84af776b3770f256a52868ba7244cb357839335dad4d29d0` | `014a0459e609261ec04e2b164ada97bf7319b6d4cda37a880af18311c3eae2a8` |
| Current and next piece | `a13626f0afbcb9c4b2bd8b5b06a112e3174b45b0a2bb94e6be469e709c4742a6` | `7b4cf8907ea4d6680fffedf4776ab487628ac658a01d9da43920f404d3c2b528` |

- **Known board.** Reuse the two original 60-second games dated December 22 with salt `tetris-preview-first` at 1024 × 768. Run the revised current-piece player, then the revised preview player.
- **Fresh board A.** December 24, salt `sdcp-horizontal-credit-a`, 1024 × 768, 90 seconds each. Run current piece, revised current piece, preview, revised preview.
- **Fresh board B.** December 25, salt `sdcp-horizontal-credit-b`, 960 × 760, 90 seconds each. Reverse that order. Keep the first attempts. Use the original practice organizer and independent adjacent-picture row scorer.
- **Selection.** A revision must clear at least three verified rows on the known board, answer all 299 known-board and 449 decisions per fresh board without errors, drops or refusals, lose no rows on either fresh board against the current release or its own parent, and clear more total fresh rows than the release. Choose the higher qualifying total, with ties going to the current-piece planner.
- **Before installing any winner.** Replay the 899-turn plain-board history. If actions differ, play the old and new notebooks on its original 180-second board and require no loss of rows or earlier defeat. Require a clean source suite, Breakout check, paired four-game circuit and an installed repeat. Otherwise keep the released notebook.
