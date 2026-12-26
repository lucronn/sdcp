# Four games on one puzzle player

I started two games with the same numbered board and the same keyboard instructions. In the second game, every arrow moved the empty square the other way. The running notebook solved them in **10.4 and 10.8 seconds**. The previous download never moved a tile in either game. [Watch all four games](https://lucronn.github.io/sdcp/#replay-74c430eba2bb8c93)

| Anonymous episode | Previous download | Fifteen trial |
| --- | --- | --- |
| Arrows move a tile | 0 confirmed moves, time expired | 24 confirmed moves, 10.4 s |
| Arrows move the empty square | 0 confirmed moves, time expired | 26 confirmed moves, 10.8 s |
| Click a line | 74 confirmed moves, time expired | 44 confirmed moves, 18.0 s |
| Click one tile | 26 confirmed moves, 10.8 s | 26 confirmed moves, 10.8 s |

Pressing Left moved the empty square right at 1.8 seconds in game one. The same key moved it left at 2.2 seconds in game two. Each player used one recorded notebook listener across all four games. The scorer decoded the numbered boards from camera pictures and matched each change to its acknowledged key or click. [Registered controls and clocks](registration.md) · [Per-game outcomes](control-games.json) · [Scoring code](score.py)

Game three switched to clicks on a 4×4 board. The trial made 44 clicks, including 23 that moved more than one tile. The previous download sent 75 clicks during the same 30-second clock. The final plain-click game matched 149/149 actions and 149/149 numbered decision boards. 145/149 decision JPEGs and 592/596 camera frames had identical bytes. Each of the four differing pictures changed by 43–57 pixels. The earlier single-game trial and its exact-picture miss are recorded separately. [Earlier comparison](../../arrow-direction/click-diagnostic.json) · [Earlier repeat](../../arrow-direction/click-repeat.json)

Kaggle completed the 27-cell notebook in a private CPU save with internet disabled. Across the four stock games, all 596 decisions and decision pictures matched the previous release on both Mac and Ubuntu. On Ubuntu the trial returned 6,418 matching replies in forward order and 6,418 in reverse order over 32 episodes. Both Ubuntu save layouts produced the expected Parquet, and both installed test suites passed 917 tests. The Fifteen notebook is the selected download. [Qualification](qualification.json) · [Private save](hosted.json) · [Mac roster](mac-stock.json) · [Ubuntu roster](ubuntu-stock.json) · [Native roster job](https://github.com/lucronn/sdcp/actions/runs/51907002022) · [Native rehearsal job](https://github.com/lucronn/sdcp/actions/runs/51907098045)

A fresh workspace and the regular practice project both installed the selected public download. The ordinary practice command replayed the 4×4, matched all 149 actions and showed the same solved picture at 18.0 seconds. Three decision JPEGs differed, at frames 104, 240 and 320. [Installation receipt](installed-entry.json) · [Original practice records](installed-entry.tar.gz)

To verify the release, download the previous Snake and current Fifteen release assets into separate directories. Run `python verify.py PREVIOUS_DIRECTORY FIFTEEN_DIRECTORY ORGANIZER_SDK` using the practice environment. It re-reads the boards and Parquet records, compares the archived responses and checks the original notebooks. [Previous release](https://github.com/lucronn/sdcp/releases/tag/snake-selected-camera-rows) · [Fifteen notebook and camera archives](https://github.com/lucronn/sdcp/releases/tag/whole-line-fifteen) · [File digests](archives.json) · [Issue 252](https://github.com/lucronn/sdcp/issues/252)
