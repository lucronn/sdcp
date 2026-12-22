# Continuing play across five screen sizes

The notebook finished **34 rounds in five minutes against the game’s medium computer**, with 23 wins, 11 draws and zero losses. The released control finished one round in the same five one-minute games. Each notebook used the same game, brief, seed and camera size as the other notebook in its pair.

| Screen | Previous release | Candidate wins | Draws | Losses |
| --- | ---: | ---: | ---: | ---: |
| 960 × 800 | 1 round | 3 | 3 | 0 |
| 440 × 760 | 0 rounds | 6 | 1 | 0 |
| 800 × 720 | 0 rounds | 4 | 3 | 0 |
| 390 × 780 | 0 rounds | 4 | 3 | 0 |
| 512 × 704, first test | 0 rounds | 6 | 1 | 0 |

The preceding candidate stalled on the 440-pixel board after one win. Three almost identical readings placed the same nine squares a few pixels apart. The new reader combines them when every mark agrees and the center of each square agrees within 5% of the cell spacing on both axes. That board now finishes seven rounds.

Every game drew all 1,200 frames and returned all 299 decisions. The accepted Next Round input followed the first visible result by a median of **0.35 seconds** across 34 inputs. The first photographed empty board arrived another **0.50 seconds** later at the median across 34 transitions.

With the original single-round instructions, the same notebook won once on each of two screens, then sent zero clicks across the final 131 decisions. [Single-round comparison and original pictures](original-brief/)

[Watch all five matched games](five-screen-rounds.mp4#t=0.75) · [Watch the 440-pixel board](five-screen-rounds.mp4#t=59.8) · [Watch the new 512-pixel board](five-screen-rounds.mp4#t=239.2) · [Independent Linux score check and rendering](https://github.com/lucronn/sdcp/actions/runs/51111346906) · [All seven results on the 440-pixel screen](seven-narrow-results.jpg) · [All score readings](results.json) · [Original photos and input receipts](camera.tar.zst) · [Scoreboard digit checks](counter-changes.json) · [Round timings](timing.json) · [First-attempt protocol](registration.md) · [Game run](https://github.com/lucronn/sdcp/actions/runs/51107819452)

## Released notebook

The downloadable notebook is the exact build that played the five comparisons. All 592 candidate source tests passed on hosted Linux and after local installation. Both Kaggle save layouts wrote the expected placeholder. The four short stock games matched the prior release on all 596 controls and all 596 decision pictures. Both players read 171 points in the race, 20 points in the maze, at least 29 seconds on the Cavebots battle clock and $540 in the space game.

[Checksums of the three re-downloaded assets](release-assets.json) · [Download the contest notebook and source](https://github.com/lucronn/sdcp/releases/tag/pictured-round-continuation) · [Stock measurements and saves](compatibility.json) · [Installed test report](installed-tests.txt) · [Selected notebook identity](selection.json)
