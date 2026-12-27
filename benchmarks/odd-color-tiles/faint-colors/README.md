# Reading a faint color difference

On the original Color Hunter board, all five samples inside one circle differed from its neighbors by three RGB levels. The selected player waited at level 29 on both Mac and Ubuntu. The new reader requires the faint color to persist across each piece and across two observations. On both archived recordings it took the first 85 decisions identically and then clicked the different circle. Moving that circle moved the click. Equal pieces, two different pieces and a change confined to the center all produced a wait. [Recorded organizer requests](archive-replays.json) · [Edited pictures](altered.json) · [Frozen package](package.json) · [Registered live courses](protocol.md)

## What happened in live play

On the new square board the selected and revised notebooks agreed for 85 decisions. At 17.2 seconds both saw the same picture. The selected notebook waited. The revision clicked the lower-left circle. The organizer delivered the click at 17.25 seconds, then showed **Level 30, You win!!!** at 17.6 seconds. Both hosts kept all three lives. Three circles had RGB (168, 46, 121). The odd one had (166, 46, 120). The movie marks the five locations actually read by the frozen code. [16-second comparison](../../../media/practice-demos/odd-color-tiles/two-levels-of-red.mp4) · [Sample positions, frames and colors](film.json) · [All twelve final screens](final-screens.png)

| Course | Selected on Mac and Ubuntu | Revised on Mac and Ubuntu |
|---|---|---|
| Fresh wide, 960 × 600 | Won at 17.6 s | Won at 17.6 s |
| Fresh square, 748 × 688 | Ended at level 29 | Won at 17.6 s |
| Original development course, 990 × 620 | Ended at level 29 | Won at 17.6 s |

The original course is a separate live rerun of the known failure. All twelve games received 149 decisions. The comparison counts the game images that actually arrived, verifies each delivered click and checks the hearts in every distinct camera image. [Mac fresh](mac-results.json) · [Ubuntu fresh](ubuntu-results.json) · [Mac original](mac-original.json) · [Ubuntu original](ubuntu-original.json) · [Ubuntu build and original artifact](ubuntu-receipt.json) · [Ubuntu original rerun receipt](ubuntu-original-receipt.json)

## How a win was checked

The independent verifier checks the visible level-30 digits, “You win!!!” lettering and Restart button against an inspected original end screen from the corresponding host. It also requires the action receipt, the changed final level and three hearts. It records an unreadable result whenever it can establish neither a win nor a still-visible board. [Mac ends](mac-finishes.json) · [Ubuntu ends](ubuntu-finishes.json) · [Win-screen checker and reference hashes](terminal.py)

The original selection criterion required an additional move to a new playable board. Its result tied on each course. The Mac checker counted 28 board changes for both players. On Ubuntu it counted 27 for each and left one contact unresolved per fresh course. The pictured transitions from 8 to 9 and 18 to 19 each changed only five pixels in its bright-text mask. It requires six. The victory screen has no pieces left to measure. The first release decision keeps the previous selection. A separate registration checks wins on two unopened courses with the same frozen notebooks. [Original target and result](qualification.json) · [Two unresolved Ubuntu counters](unsettled-levels.png) · [New win criteria](win-check/protocol.md)

## Checking the rest of the notebook

Both notebooks received identical recorded organizer requests from all four public starters and chose the same controls 596 times out of 596. The revised notebook reproduced all 149 controls in each of the two earlier Faint square games. Kaggle completed private offline version 1. Its downloaded notebook matched 447 of 447 responses on the new Mac wide and square games and the original course. [Per-game totals](public-starters.json) · [Every compared action](public-controls.jsonl) · [Landscape replay](square-landscape.json) · [Portrait replay](square-portrait.json) · [Kaggle receipt](kaggle/hosted.json) · [Returned wide](kaggle/wide-replay.json) · [Returned square](kaggle/square-replay.json) · [Returned original](kaggle/original-replay.json)

## Reproduce

Extract either fresh-course archive into a directory and run `python advances.py DIRECTORY` with Python 3.12, NumPy, Pillow and Polars. For an original-course archive add `--original`. Save the resulting JSON and run `python terminal.py DIRECTORY RESULT.json mac`, using `ubuntu` for Ubuntu recordings. The four public games can be restored from the [original mixed practice camera](../../mixed-practice-roster/complete-camera/) and compared with `public_replay.py`. Run `python qualification.py` to check the published result. [Archive hashes](archives.json) · [Source and notebook build](build.py)

The later win-screen comparison used two unopened courses. The revision won both on both hosts. [Win-screen result and final pictures](win-check/)
