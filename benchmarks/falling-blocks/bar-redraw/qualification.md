# Should the three falling-block changes go into the contest download?

I’m comparing the [current selection](../cleared-entry/selection.json) with [bar-redraw](candidate.json). The trial adds one-picture landing recovery, a delayed drop check and the fix for a bar appearing over an incomplete pile. The public files differ in one of 31 cells. I’ll use the first attempt on each board, with the same seed for each pair and alternating order.

## Eight fresh boards

The [registered pairs](comparison/protocol.json) use both public release archives rebuilt from source. The same verified organizer, board and clock apply to each. Every game runs for 180 seconds at 20 Hz. Keep every result and its supplied pictures. Check the opening, all input and picture timestamps, both command streams through their first difference, and the source of each responding player. Require 3,600 frames drawn, 3,596 delivered pictures, 899 replies, 898 clean following receipts, no input timeouts and no earlier loss in any pair.

Use the [camera counter](../entry-frame/score.py) and the [previous final-packet check](results.py) when the game ends immediately after a clear. Require all counted rows and final placements to be visible and verified. A row removes ten cells. Divide all removed cells plus the final fixed cells by four to count pieces. The practice gateway writes a zero placeholder.

Require at least as many rows **and** pieces over all eight games, with at least one total strictly higher. Report every individual change. Missing evidence or a failed test keeps the prior selection. [Game runner](comparison/play_pair.py) · [Full replay](comparison/replay_pairs.py) · [Scoring](comparison/score_pairs.py)

## Conditions for selection

1. Match the public [notebook and source](package.json), 29 installed modules and seven compiled helpers. Match the selected release’s other modules. Check the [three practice builds](README.md) and the installed development player separately.
2. Compare the public notebook, the client’s serialized upload and the saved Kaggle copy. Require **59,759 decisions per copy**. Freeze 24,700 other decisions including four long maze runs, 897 alternate-layout decisions and 26,970 replies on the 30 previous trial cameras. The candidate can differ from the historical player. Require exact replay of the seven bar-redraw games, the second Left on U and all 7,192 new trial replies. Match commands and arguments across the three copies.
3. Compare all four starters against cleared-entry on Ubuntu and on the Mac. Require 596 matching decision pictures and commands on each host, the same four visible outcomes, 592 clean following receipts per run and zero timeouts. Check the 102 organizer files and both supported input layouts on Ubuntu.
4. Freeze both local copies and the comparison before a private CPU save with Internet disabled and the competition attached. Check the saved version, ordered cell sources, helpers and one-row placeholder parquet. Verify the participant that actually ran on the Mac.
5. After qualification, verify the selected public download and a fresh Ubuntu installation. Rehearse the versioned client request with transport stopped locally. This test uses zero ranked submissions.

[Original comparison](https://lucronn.github.io/sdcp/#replay-ed1c123b8a13dfa0) · [Previous qualification](../cleared-entry/qualification.md)
