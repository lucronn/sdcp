# Two unopened Color Hunter courses

The earlier comparison found a win that a count of playable boards could not credit. Before either of these two additional courses was played, both contestants, dimensions, seeds, clocks and the victory criterion were registered publicly. The same two frozen notebooks played on each host. [Registered protocol](protocol.md) · [Public registration](https://github.com/lucronn/sdcp/issues/303) · [Earlier result](../qualification.json)

| Course | Previous notebook | Faint-color reader | Mac and Ubuntu |
|---|---|---|---|
| 896 × 660 | Ended at level 28 | Won at 17.6 s | Three hearts throughout |
| 816 × 636 | Ended at level 29 | Won at 17.6 s | Three hearts throughout |

All eight first runs supplied 149 decisions, with no missed ticks. Each recorded win includes the delivered input, the game’s printed level 30, the victory message and the Restart button. Each losing run ended with a visible board. The revision gained **two wins on each host** and met the registered selection criterion. [Watch the 11-second Ubuntu comparison](../../../../media/practice-demos/odd-color-tiles/two-unopened-boards.mp4) · [Original final pictures](final-screens.png) · [Qualification](qualification.json)

The scorer was checked against 58 earlier nonterminal boards on each host. None matched the level-30 threshold. Neither a level-29 header over a win message nor a level-30 header over pieces passed. Removing the win message or the receipt also prevented a confirmed win. The comparison uses only recorded pictures and gateway receipts. [Mac controls](mac-terminal-controls.json) · [Ubuntu controls](ubuntu-terminal-controls.json) · [Scoring logic](../terminal.py)

The stored-release check matched all 596 controls in four public games and all 298 in the two previous square games. Kaggle's downloaded notebook also matched all 298 on the two new courses. The normal development build passed 990 tests and reproduced all 149 decisions on the earlier square Color Hunter course. [Public games](../public-starters.json) · [Kaggle oblong replay](kaggle-oblong.json) · [Kaggle compact replay](kaggle-compact.json) · [Development source](working-source.json) · [Development replay](working-replay.json)

I also replayed Kaggle's downloaded notebook against the four public starters. All 596 actions matched the published release and the original play. On the eight-game recording, the first seven games matched the original play in full. On the fifth Warehouse decision the previous release, this release and the Kaggle copy all pressed Down, where the original player pressed Up. The replay stops at the first changed action, so this comparison gives no later Warehouse result. [Original mixed camera](../../../mixed-practice-roster/complete-camera/) · [Per-game counts, notebook identities and first difference](../kaggle/returned-public-games.json)

Extract the corresponding release archive, then run `python ../advances.py DIRECTORY --win-courses` from this directory and compare its output with the host's results below. Run `python ../terminal.py DIRECTORY RESULTS.json mac` or use `ubuntu` to read the last pictures. Finally run `python ../qualification.py --win-check`. [Mac original records](mac-results.json) · [Ubuntu original records](ubuntu-results.json) · [Ubuntu artifact receipt](ubuntu-receipt.json) · [Mac terminal frames](mac-finishes.json) · [Ubuntu terminal frames](ubuntu-finishes.json) · [Archive digests](archives.json)
