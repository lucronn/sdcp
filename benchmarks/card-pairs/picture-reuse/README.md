# Reading the same card picture once

On three one-minute games, 419 of the 897 pictures sent for a decision were exact repeats of the previous one. The new player keeps the last JPEG and the visible card measurements. It still checks the clock and the last input receipt every turn. All 897 replies matched the installed player, down to the click coordinates. [15-second replay of a fresh shuffle](reading-the-same-picture.mp4) · [Test registered before timing](https://github.com/lucronn/sdcp/issues/72)

| Recorded game | Exact repeats out of 299 | Previous decision CPU | New decision CPU | Median paired saving |
| --- | ---: | ---: | ---: | ---: |
| First deck | 153 | 338 ms | 225 ms | 33.1% |
| Second shuffle | 132 | 346 ms | 247 ms | 29.6% |
| Smaller window | 134 | 874 ms | 521 ms | 39.6% |

CPU time covers all 299 decisions per game on the Mac. Each column shows the median of five passes. The last column compares the two players within each pass, alternating which ran first. Each turn received its own JPEG buffer, as it would from the gateway. [All 30 timings and control hashes](timing.json) · [Measurement code](measure.py)

## The fresh game

The frozen notebook answered all 299 turns and cleared the fifth pair at **38.8 seconds**. Every square was empty at 40 seconds. The previous notebook also reproduced all 299 controls when replayed against this fresh recording. The host ran 438 source tests and rebuilt the selected Mac notebook from the installed source. [Game receipts](fresh/observations.json) · [Five matching pairs](fresh/five-pairs.jpg) · [Empty board](fresh/empty-board.jpg) · [Mac selection](selection.json)

The first picture check counted four pairs. On the two orange buses the measured centers of the white ink differed vertically by 0.45 pixels. Rounding to the nearest pixel missed the match. Checking both neighboring pixel positions at the original size found two consecutive matching frames, followed by two empty frames. The same rule rejected all 40 nonmatching combinations of the ten cards. This changed the offline count after play. The notebook and recording were frozen throughout. [Original four-pair reading](fresh/initial-matches.json) · [The two buses](fresh/witness/523.jpg) · [All five verified pairs](fresh/matches.json) · [45-combination audit](fresh/picture-audit.json)

## Reproduce

Download the [previous notebook and smaller-window recording](https://github.com/lucronn/sdcp/releases/tag/card-player-mac-selection), [two earlier game recordings](https://github.com/lucronn/sdcp/releases/tag/playing-past-the-hand) and [new notebook and fresh game](https://github.com/lucronn/sdcp/releases/tag/card-picture-reuse). Extract each earlier recording into its own directory named after its archive. Use the organizer SDK and Python environment documented in the [original practice](../deck-choice/playing/smaller-board/).

```sh
python rebuild.py previous.ipynb rebuilt.ipynb
python measure.py /path/to/three-extracted-runs /path/to/organizer previous.ipynb rebuilt.ipynb
python align_faces.py fresh.tar.gz
python movie.py fresh.tar.gz replay.mp4
python verify_results.py --check
```

The release contains the exact notebook selected on the Mac. The game, original artwork and pinned source are credited with the [fixture manifest](../deck-choice/fixture.json).
