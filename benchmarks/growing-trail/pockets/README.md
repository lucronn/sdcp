# Two four-minute games without a reset

I gave the snake a choice between an opening with **18 empty squares** and another with **562**. The snake was 44 squares long. The previous notebook chose the small opening, ate the food and restarted. The trial took the other opening and kept all 44 squares. [Watch the 14-second comparison](first-choice.mp4) · [Watch the four-minute game in one minute](four-minutes.mp4)

![The same game picture with the two reachable regions marked](openings.png)

| Four-minute game | Previous longest | Trial longest | Previous resets | Trial resets | Previous food | Trial food |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Wide board | 45 | 80 | 1 | 0 | 79 | 73 |
| Fresh seed | 50 | 85 | 1 | 0 | 79 | 75 |

Both pairs made the same moves until the new space check changed a decision. On the wide board that took 560 decisions. The gateway accepted Left instead of Right at 112.2 seconds. At 116.4 the previous snake had one square and the trial had 44. On the fresh seed they agreed for 626 decisions. The trial pressed Up at 125.4 seconds and still had 49 squares when the previous snake restarted at 132.4. All four games answered 1,199 of 1,199 turns. [Check the keys and the pictured lengths](first-live-collapses.json)

I compared gateway response times on the identical pictures and moves before each split. The median paired difference was +0.019 ms on the wide board and +0.012 ms on the fresh seed. The trials shared the Mac, and these times include the gateway. Both four-minute comparisons met the registered screening thresholds. The same frozen notebook is now playing ten minutes on each seed. [Timing records](timing.json) · [Ten-minute registration](https://github.com/lucronn/sdcp/issues/44#issuecomment-7874070031)

## How the comparison worked

The players ran as actual notebooks through the unchanged organizer gateway on the same external Snake game used in the ten-minute comparison. Each played four minutes on the wide December 19 and fresh December 20 seeds. The agent received anonymous JPEGs, ordinary controls and the preceding action receipt. The first player was the previous long-game trial ending in `fd7d1a`. The second changed one source cell. It can reject a food route only after measuring the effect of a turn, when the intended side has fewer pictured open squares than the visible body and a legal alternative has enough. The search stops once it has found that many squares. [Registered comparison](https://github.com/lucronn/sdcp/issues/44) · [Frozen notebooks](identity.json) · [Source change](room-for-the-body.patch)

In the previous wide run the gateway accepted Right at frame 2245. The snake ate the food at the end of that passage and grew to 45 before it reset. The picture shows how much space was open at 112.2 seconds. Later movement can free or occupy cells. [Original picture and both regions](openings.png) · [Coordinates, receipt and reset](first-pocket.json)

Food counts require the head to reach the previous food, a new food location and visible growth. Restarts require consecutive delivered pictures. The archives contain the original JPEGs, every notebook decision, the organizer's game record and the submitted Parquet row. The organizer provides no score for this external game. [Compare the first decisions](changes.json) · [All four original outcomes](games.json) · [Registered criteria](screen.json)

To reproduce the measurements, use Python with NumPy, Pillow and Polars. FFmpeg encodes the two replays.

```sh
python -m unittest discover -p 'test_*.py'
python verify_openings.py
python measure_pocket.py games
python measure_pocket.py changes
python measure_pocket.py screen
python openings_figure.py
python film.py
```
