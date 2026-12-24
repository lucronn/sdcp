# When the board moves after the first click

The menu on an independent four-pad game disappears as soon as the requested mode is clicked. Every pad moves up 157 pixels. Both earlier notebooks stayed on the menu. I changed the participant to read the requested button from the opening picture, then find all four of its original colors again after the layout moves. The mode name leaves the player at that point. It must infer what to repeat from the flashes. [Watch the same first Easy game on the two players](../../../../media/practice-demos/independent-memory-modes/when-the-pads-move.mp4) · [Player changes](player.patch) · [Upstream game](https://github.com/DG-Expert/The-Simon-Game/tree/cf36595154a307ffd4f440702fa54b7e80a455cf)

| Fresh Mac opening | Selected notebook | Previous experiment | New experiment |
| --- | ---: | ---: | ---: |
| Easy, 1366 × 1000 | 0 | 0 | 6 rounds |
| Hard, 1366 × 1000 | 0 | 0 | 1 round |
| Easy, 1536 × 1024 | 0 | 0 | Incomplete recording |
| Hard, 1536 × 1024 | 0 | 0 | 7 rounds |

The first Easy game showed red, red, green before the third answer. The player returned all three. The wider Hard game showed only green in round three. The player supplied the remembered green and yellow, then green. The scorer checked the actual pad flashes, the accepted clicks, their visible echoes and the next level heading. Every counted run delivered 596 consecutive pictures and 149 decisions in 30 seconds. The organizer's numeric score is unavailable for this external game. [Every Mac cue, answer and next-level frame](results.json) · [Independent scorer](audit_camera.py)

The first Hard game repeated its opening red on round two. The notebook could still explain that flash two ways and withheld its answer. The wider Easy recording missed frames 5 through 8 and one decision. Neither case met the registered three-round minimum. I kept the original attempts and the previous contest-practice download. [Criteria frozen before play](https://github.com/lucronn/sdcp/commit/b32f9707aa47c25eed152b95e8973d9b948f0f94) · [Selected notebook](https://github.com/lucronn/sdcp/releases/tag/one-new-light)

At 840 × 740, two pads are offscreen. The candidate recorded 149 skips. On three earlier controlled boards it reproduced all 447 decisions and all 1,788 pictures. Its completed rounds were seven for a single addition, six for a full replay and one on the ambiguous board, matching the previous experiment. The installed candidate passed 834 tests. [Controlled results](regression.json) · [Installed test output](installed-tests.txt)

## Same games on Ubuntu

All eight runs from the two earlier players had complete recordings and cleared zero rounds. The new player missed frames 5–8 in three runs. In the one complete run, the 1536-pixel Easy menu, it skipped every turn. Neither thumbnail size recognized that printed button when I replayed the exact Ubuntu camera image through the frozen reader on the Mac. The three interrupted native runs returned their first clicks in 176–202 ms. Their next decision arrived at frame 12. None earned a verified round under the published rules. [Ubuntu recordings and scored receipts](results-ubuntu.json) · [Each native opening reply and both text readings](opening-check.json) · [Native workflow](https://github.com/lucronn/sdcp/actions/runs/51655942328)

On all four standard 30-second games, the experimental notebook reproduced all 596 decisions and all 596 decision-time pictures on each host, with the same displayed results. It also wrote the expected placeholder parquet from both organizer directory layouts on Ubuntu. The failed independent-game criteria still govern selection. [Mac circuit](stock-mac.json) · [Ubuntu circuit](stock-ubuntu.json) · [Two Linux save checks](stock-saves-ubuntu.json)

## Reproduce

Download the original recordings and notebooks from the [practice release](https://github.com/lucronn/sdcp/releases/tag/independent-memory-modes). Extract the Mac archives into one directory. Run `python audit_camera.py RECORDINGS` in this directory with Pillow installed. To inspect the original heading crops use `--sheet headings.jpg`. The [frozen notebooks](builds.json), [transcriptions](headings.json), [original Mac headings](headings-mac.jpg), [original Ubuntu headings](headings-ubuntu.jpg), [game staging and pinned dependencies](stage.py) and [recording archive hashes](archives.json) identify the inputs. The [Ubuntu qualification](qualification.md) uses the same participants and four cases.
