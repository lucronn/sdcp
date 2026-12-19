# Checking the space before going after food

Checking the space before taking a food route cut restarts from seven to three across two ten-minute games. Both snakes grew longer. I kept the previous contest notebook because the new one needed 171 food pickups on the second board and managed 167. [Watch ten minutes in one minute](ten-minutes.mp4) · [Recheck both games](ten-minutes.json)

| Ten-minute game | Previous longest | Trial longest | Previous resets | Trial resets | Previous food | Trial food |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Wide board | 77 | 86 | 3 | 2 | 184 | 176 |
| Fresh seed | 85 | 96 | 4 | 1 | 190 | 167 |

![Length of both snakes over ten minutes on each board](ten-minute-length.png)

On each board, all 1,199 four-minute pictures and moves matched the start of the ten-minute run. The new notebook answered every scheduled decision across the two long games. Replaying all 5,998 decisions showed it changed eight food routes. Seven changes pressed a different arrow. One let the snake carry on straight. [All eight board positions](ten-route-checks.json) · [Picture and input checks](route-receipts.json) · [Registered thresholds](https://github.com/lucronn/sdcp/issues/44#issuecomment-7874070031)

On the fresh seed the trial went 39.4 seconds without a confirmed pickup. Its only restart came during that stretch, at 4 minutes 52.4 seconds. It then grew to 96 squares by the end of the game. I compared the same frozen notebook with the previous player's complete ten-minute games on the same seeds. [Previous runs](../long-games/paired.json) · [Original wide-board recording](ten-wide.tar.xz) · [Original fresh-seed recording](ten-fresh.tar.xz)

## The first four minutes

I gave the snake a choice between an opening with **18 empty squares** and another with **562**. The snake was 44 squares long. The previous notebook chose the small opening, ate the food and restarted. The trial took the other opening and kept all 44 squares. [Watch the 14-second comparison](first-choice.mp4) · [Watch the four-minute game in one minute](four-minutes.mp4)

![The same game picture with the two reachable regions marked](openings.png)

| Four-minute game | Previous longest | Trial longest | Previous resets | Trial resets | Previous food | Trial food |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Wide board | 45 | 80 | 1 | 0 | 79 | 73 |
| Fresh seed | 50 | 85 | 1 | 0 | 79 | 75 |

Both pairs made the same moves until the new space check changed a decision. On the wide board that took 560 decisions. The gateway accepted Left instead of Right at 112.2 seconds. At 116.4 the previous snake had one square and the trial had 44. On the fresh seed they agreed for 626 decisions. The trial pressed Up at 125.4 seconds and still had 49 squares when the previous snake restarted at 132.4. All four games answered 1,199 of 1,199 turns. [Check the keys and the pictured lengths](first-live-collapses.json)

I compared gateway response times on the identical pictures and moves before each split. The median paired difference was +0.019 ms on the wide board and +0.012 ms on the fresh seed. The trials shared the Mac, and these times include the gateway. Both four-minute comparisons met the registered screening thresholds. [Timing records](timing.json) · [Ten-minute registration](https://github.com/lucronn/sdcp/issues/44#issuecomment-7874070031)

## Ordinary games and the retained notebook

| Game | Mac previous | Mac trial | Linux previous | Linux trial |
| --- | ---: | ---: | ---: | ---: |
| Race points | 169 | 169 | 169 | 169 |
| Maze points | 20 | 20 | 20 | 20 |
| Cave | 2 buildings, 29.0 s | 2 buildings, 29.0 s | 2 buildings, 29.0 s | 2 buildings, 29.0 s |
| Flight earnings | 540 | 540 | 550 | 550 |

Every first Linux outcome held. Both players answered 596 of 596 ordinary turns on Mac and 590 of 596 on Linux. Each host also passed all 350 project tests. The retained notebook then scored one point in a fresh six-second maze on each host. Mac answered all 29 turns. Linux answered the first 28 and missed the last. I checked that last turn against the six-second schedule separately from gaps between received pictures. [First circuits](ordinary.json) · [Selection criteria](qualification.json) · [Active notebook receipts](selected/)

## How the comparison worked

The players ran as actual notebooks through the unchanged organizer gateway on the same external Snake game used in the ten-minute comparison. Each played four minutes on the wide December 19 and fresh December 20 seeds. The agent received anonymous JPEGs, ordinary controls and the preceding action receipt. The first player was the previous long-game trial ending in `fd7d1a`. The second changed one source cell. It can reject a food route only after measuring the effect of a turn, when the intended side has fewer pictured open squares than the visible body and a legal alternative has enough. The search stops once it has found that many squares. [Registered comparison](https://github.com/lucronn/sdcp/issues/44) · [Frozen notebooks](identity.json) · [Source change](room-for-the-body.patch)

In the previous wide run the gateway accepted Right at frame 2245. The snake ate the food at the end of that passage and grew to 45 before it reset. The picture shows how much space was open at 112.2 seconds. Later movement can free or occupy cells. [Original picture and both regions](openings.png) · [Coordinates, receipt and reset](first-pocket.json)

Food counts require the head to reach the previous food, a new food location and visible growth. Restarts require consecutive delivered pictures. The archives contain the original JPEGs, every notebook decision, the organizer's game record and the submitted Parquet row. The organizer provides no score for this external game. [Compare the first decisions](changes.json) · [All four original outcomes](games.json) · [Registered criteria](screen.json)

Use Python with NumPy, Pillow and Polars for the measurements. The replay renderer uses FFmpeg and Matplotlib.

```sh
python -m unittest discover -p 'test_*.py'
python verify_openings.py
python measure_pocket.py games
python measure_pocket.py changes
python measure_pocket.py screen
python ten_minutes.py
python check_route_pictures.py
python openings_figure.py
python film.py
python film.py --ten-minutes
```
