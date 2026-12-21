# Can it return the ball?

On this Breakout board, the paddle returned two balls and missed three. Both the earlier keyboard-start notebook and the notebook selected after the Tetris study showed the same five encounters on the same seed. Each answered 149 decision packets. [Play the full run](can-it-return-the-ball.mp4) · [Scorecards with the original frame hashes](contacts.json)

| Game time | Outcome | Ball center x | Visible paddle span x |
| --- | --- | ---: | ---: |
| 5.70 s | Miss | 661 | 502–583 |
| 10.50 s | Return | 545 | 502–583 |
| 12.10 s | Return | 567 | 558–639 |
| 14.15 s | Miss | 309 | 432–513 |
| 19.15 s | Miss | 620 | 516–597 |

The replay shows all 596 delivered pictures at their original 20 frames per second, through 29.80 seconds of the 30-second practice game. The court is enlarged from the selected notebook's original pictures. The counters update when the two following pictures confirm what happened. [Selected run](game.tar.gz) · [Earlier run](../../bricks-trial/game.tar.gz) · [Organizer receipt](gateway.json) · [Game source and revision](../../source.json)

The scorekeeper follows the dark ball and the orange paddle in five consecutive pictures. A return requires the descending ball to turn upwards over the paddle. A miss requires it to cross the paddle's top edge outside its span and keep falling. The scorer ignores incomplete sightings, stationary serves and rebounds high on the court. Coordinates are pixels from the upper left of the original 1024 × 768 picture. The recorded time is the middle picture of each five-frame sequence.

Run `python contacts.py --check` with Python 3.11 or later, NumPy and Pillow. To render the replay, run `python film.py breakout-replay.mp4` with FFmpeg available. [Scorer](contacts.py) · [Replay renderer](film.py)
