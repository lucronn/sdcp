# A deeper search from the same pictured board

The previous practice notebook lost 8–56. The revised notebook lost 31–33 against the same fixed-depth opponent on the Mac. Both reached a full board in about 24 game seconds, delivered 299 decisions and had no drops or restarts. With ten squares left on its new path, black could still force a two-disc loss, and it found that line. [Watch both rounds](playing-deeper.mp4) · [Mac scorecards](mac-original.json) · [Final choices](mac-original-endings.json) · [Raw cameras and inputs](https://github.com/lucronn/sdcp/releases/download/reversi-fixed-depth-comparison/lookahead-mac-original.tar.zst)

On a fully visible board the player examines up to 45,000 positions per move, deepening one ply at a time. It uses the last depth it finished. Its position score also weighs available moves and discs bordering empty squares. The measured change in playing strength includes both the search and the scoring change. The previous Python chooser is available if the native library cannot load. Across the earlier game's 29 black decisions, the native search finished six to ten plies whenever more than one legal move was available. The median time for planning alone on those recorded positions was 1.61 ms on the Mac. [Individual depths, times and legal choices](mac-planning.json) · [Implementation patch](planner.patch) · [Tested notebook](https://github.com/lucronn/sdcp/releases/download/reversi-fixed-depth-comparison/lookahead-trial.ipynb) · [Rebuildable source](https://github.com/lucronn/sdcp/releases/download/reversi-fixed-depth-comparison/lookahead-source.tar.gz)

On Ubuntu the original reader skipped the fixed-depth board. The four discs were smaller and two had five agreeing outer samples, one short of its threshold. The revised reader checks eight closer pixels in an uncertain cell. It requires at least seven to agree, plus four matching outer samples. Prior cropped-board recordings reproduced all 1,196 decisions. The four public game recordings reproduced all 1,046 decisions. [Earlier Ubuntu opening](../fixed-depth-ubuntu.json) · [Cropped-board controls](clipped-controls.json) · [Four public games](public-controls.json)

The first search prototype also finished 31–33 on the Mac. It failed the existing early-corner test. The revised build restored the sole available corner preference before the endgame and passed 773 installed tests on the Mac. [First result](first-trial.json) · [First test run](first-installed-tests.txt) · [Revised package](package.json) · [Original comparison and seed](https://github.com/lucronn/sdcp/issues/167)

## Both seeds and both opponents

| Original game and camera | Previous practice player | Revised player |
| --- | --- | --- |
| trineutron, first seed, Mac | 8–56 | 31–33 |
| trineutron, fresh seed, Mac | 10–54 | 16–48 |
| trineutron, first seed, Ubuntu | Stayed at 2–2 | 31–33 |
| trineutron, fresh seed, Ubuntu | Stayed at 2–2 | 16–48 |
| fuyu77, full window, Ubuntu | Won 56–8 | Won 60–4 |

Black is the participant in every row. On each of the two fixed-depth seeds, Mac and Ubuntu reconstructed the same ordered sequence of 60 moves through the original images. Both reached the same terminal board at frame 486. On Ubuntu the revised build delivered all 897 scheduled decisions across three games, with zero errors, refusals, drops or restarts. The previous build delivered 298 of 299 on the fresh Ubuntu opening and 299 on the other two.

[Fresh-seed Mac scorecards](mac-fresh.json) · [Both platforms](cross-platform.json) · [First Ubuntu seed](fixed-depth-ubuntu.json) · [Fresh Ubuntu seed](fixed-fresh-ubuntu.json) · [Original full-window opponent](full-window-ubuntu.json) · [Hosted games](https://github.com/lucronn/sdcp/actions/runs/51408385028)

The same notebook passed 773 installed tests on Ubuntu and produced the expected Parquet file in both Kaggle mount layouts. Both saves loaded all seven compiled helpers. [Installed tests](ubuntu-installed-tests.txt) · [Kaggle layout receipts](ubuntu-saves.json) · [Original Ubuntu cameras and inputs](ubuntu-archives.json) · [Fresh-seed Mac archive](mac-fresh-archive.json)

## Current upstream timed opponent

I also ran the final notebook against the original timed revision on the Mac. It placed two pictured black discs and saw one white reply before the first restart. The organizer restarted the browser twice, dropped two inputs and stopped after 13.3 of 60 game seconds. The last camera showed a reset 2–2 opening. The release stays in practice. [Timed-game receipt](timed-upstream.json) · [Original timed cameras and inputs](https://github.com/lucronn/sdcp/releases/download/reversi-fixed-depth-comparison/lookahead-timed-upstream.tar.zst)
