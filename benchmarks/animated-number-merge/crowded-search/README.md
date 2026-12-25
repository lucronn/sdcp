# When two squares are empty in 2048

At 18.6 seconds the two players received the exact same JPEG. They had made the same first 34 moves. Looking four moves ahead chose **right**. Looking five ahead chose **left**. A sixth move exceeded the budget, so the revised player kept the last completed answer. The extra search recovered more crowded positions in the rule simulation. It also cost 40 points on this particular browser save. [Watch the two games](../../../media/practice-demos/crowded-2048/two-saved-games.mp4) · [Replay the two first different decisions](first-different.json) · [Public test plan](registration.md)

## What changed in the player

The notebook reads the numbers on the board from the organizer's pictures. The existing native player compares legal moves and possible random tiles. The revision uses the previous depth on open boards. With three empty cells it tries a fifth move. With two or fewer it also tries a sixth. The extensions share a limit of 24,000 newly evaluated player positions per decision. An incomplete search cannot replace a completed answer. The experiment changed one C source file in the selected public notebook. The Python agent and the game controls are identical. [C change](search.patch) · [Budget and fallback tests](test_crowded_search.py) · [Build and notebook hashes](package.json)

## Two browser saves

Each pair started in the original 2048 game with the same saved board, seed and first JPEG. Both freezes received the public organizer camera and action receipts for 90 seconds. Each score below is a board score printed by 2048. The organizer practice stub returned zero for these custom fixtures. [Pictures, final scores, actions, missing turns and banners](games.json) · [Full cameras and receipts](https://github.com/lucronn/sdcp/releases/tag/crowded-number-search)

| Saved game | Current player | Deeper search | First confirmed win banner |
| --- | ---: | ---: | --- |
| A, starting at 12,160 | 15,196 | 15,156 | Neither within 90 s |
| B, starting at 16,492 | 20,920 | 20,920 | 16.4 s and 16.0 s |

The automatic digit reader left the final score unresolved in all four runs. The final pictures show both score boxes. On A/current, a “+4” covers part of the left number. The previous picture shows 15,192 in both boxes, the final right box shows 15,196, and the addition agrees. A second read with Apple Vision returned BEST 15,196 and misread the overprinted left box as 15,154. The other three endings have matching legible counters, which Vision also read correctly. Both B win banners repeat in consecutive pictures. The revised notebook missed the registered condition for better live play. [Four final score crops](last-counters.png) · [Picture before the last addition](before-final-merge.png) · [Score review](read_endings.py)

## Rule simulations

Each pair played from the same board with the same seed. The 96 archived starts combine six positions from three earlier losses with 16 continuations each. The 32 fresh starts use eight new midgame boards and four continuations each. Each game gets at most 64 moves. A win ends the continuation and counts as surviving. Mac and Ubuntu produced identical move, spawn and score traces on both panels. [Original registration](registration.md) · [Mac results](mac-continuations.json) · [Ubuntu results](ubuntu-continuations.json)

| Outcome | Current player | Deeper search |
| --- | ---: | ---: |
| Archived continuations survived | 93/96 | 96/96 |
| Archived continuations reaching 2048 | 37/96 | 41/96 |
| Archived merge points | 229,528 | 244,028 |
| Fresh continuations survived | 32/32 | 32/32 |
| Fresh continuations reaching 2048 | 0/32 | 0/32 |
| Fresh merge points | 33,004 | 33,052 |
| Full games won from two tiles, on each host | 16/16 | 16/16 |

Seven of the archived continuations gained a win and three lost a win within the 64-move window. The slower 5% of decisions on those boards started at **0.77 ms** for the current player and **1.38 ms** for deeper search on Ubuntu. The Mac readings were **2.50 and 4.23 ms**. This is CPU time in the move chooser. It excludes camera delivery and rendering. [Ubuntu timings](ubuntu-continuations.json) · [Mac timings](mac-continuations.json)

The 16 ordinary openings were registered separately before either player ran them. Both reached 2048 on all 16, on both machines. On one seed, both downloads independently chose different arrows on Mac and Ubuntu at move 668. The other 15 full-game traces match across hosts for each player. All four sets replayed legally to their recorded ending. The usual contest download stays in place. [Full-game registration](full-games.md) · [Each seed and the first host disagreement](full-games.json) · [Candidate download](https://github.com/lucronn/sdcp/releases/tag/crowded-number-search)

The frozen notebook passed 875 installed tests on Mac and Ubuntu. It played the four stock games on Ubuntu, and both public save layouts were checked. [Stock circuits and save checks](ubuntu-stock.json) · [Installed suite](installed-tests.txt)

## Reproduce the study

Download the two rules archives from the release and extract them under separate Mac and Ubuntu directories. From this directory run `python verify.py PATH/panel` per host and `python verify_full.py MAC/full UBUNTU/full`. Each game archive contains original JPEGs by digest, camera requests, submitted controls and the practice response. The film receipt identifies the sampled JPEG used on each side. The browser study, hosted rule panels and stock checks can be rerun through the public GitHub workflow. [Continuation checker](verify.py) · [Full-game checker](verify_full.py) · [Film frame references](film-frames.json) · [Download hashes](archives.json) · [Four browser games and continuations](https://github.com/lucronn/sdcp/actions/runs/51732140644) · [Stock and full games](https://github.com/lucronn/sdcp/actions/runs/51732383029)

To rebuild the film, extract the camera-readings archive, and put each original game archive in the corresponding camera directory as `original-game.tar.gz`. Run `read_endings.py` and `explain.py` for the two score and decision records. The latter takes the extracted frozen candidate source directory alongside its original source archive. Pass the camera directory, continuation summary, full-game output directory, output movie path and frame receipt path to `film.py`.
