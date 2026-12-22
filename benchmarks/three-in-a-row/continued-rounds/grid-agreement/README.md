# Continuing play across five screen sizes

The notebook finished **34 rounds in five minutes against the game’s medium computer**, with 23 wins, 11 draws and zero losses. The released control finished one round in the same five one-minute games. Each notebook used the same game, brief, seed and camera size as its paired opponent.

| Screen | Previous release | Candidate wins | Draws | Losses |
| --- | ---: | ---: | ---: | ---: |
| 960 × 800 | 1 round | 3 | 3 | 0 |
| 440 × 760 | 0 rounds | 6 | 1 | 0 |
| 800 × 720 | 0 rounds | 4 | 3 | 0 |
| 390 × 780 | 0 rounds | 4 | 3 | 0 |
| 512 × 704, first test | 0 rounds | 6 | 1 | 0 |

The preceding candidate stalled on the 440-pixel board after one win. Three almost identical readings placed the same nine squares a few pixels apart. The new reader combines them when every mark agrees and every square center falls within 5% of one cell spacing. That board now finishes seven rounds.

Every game drew all 1,200 frames and returned all 299 decisions. The accepted Next Round input followed the first visible result by a median of **0.35 seconds** across 34 inputs. The first photographed empty board arrived another **0.50 seconds** later at the median across 34 transitions.

The same notebook also heard the original instruction to complete a single round on two screens. It won once on each, then sent zero clicks across the final 131 decisions. [Single-round comparison and original pictures](original-brief/)

[All seven results on the 440-pixel screen](seven-narrow-results.jpg) · [All score readings](results.json) · [Original photos and input receipts](camera.tar.zst) · [Scoreboard digit checks](counter-changes.json) · [Round timings](timing.json) · [First-attempt protocol](registration.md) · [Game run](https://github.com/lucronn/sdcp/actions/runs/51107819452)
