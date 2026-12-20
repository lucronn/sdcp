# Solving a new Flip board in 15 clicks

The previous contestant waited on the opening picture. The updated player reads the small diagram on each tile to predict which squares a click will flip. On a new random *Flip* board, it lit all 25 squares in **15 physical clicks**. It predicted the effect of 12 tiles it had never clicked on that board. **All 12 predictions matched** the next board. The game itself displayed “COMPLETED! Moves: 15.” [Play the replay](fresh-flip.mp4) · [See the original finish counter](fresh-random/status-after.png)

On click three the diagram predicted that five squares would flip. The player recorded the entire forecast before moving the pointer. At the next input all 25 squares matched, including the five it expected to change. The replay pauses there for three seconds so you can compare both boards. The board on the left comes from the desktop crops. The counter advances on each physical button release. [Original pictures and input receipts](fresh-random/take1.tar.gz) · [Forecast checks](fresh-result.json) · [Decoded movie checks](movie.json)

This was a fresh 5×5 random board from Simon Tatham’s *Flip* on the Linux desktop VM. The player saw the printed instructions, board pictures, clock and action acknowledgements. The host chose the board and independently read its finish message. The old contestant waited on the first two recorded pictures, through the first click made by the new player. On both Mac and Linux the new notebook also reproduced all 178 decisions, including 51 clicks, across the four earlier puzzle recordings. [Full-notebook replays](participant-replays.json) · [Earlier 65-versus-26-click comparison](../) · [Test registered before opening the new board](https://github.com/lucronn/sdcp/issues/37#issuecomment-7896096510)

## Four organizer practice games

I installed the puzzle reader on Mac and Linux after it answered all 596 public practice turns on each and matched all four previous game outcomes. Both native builds reproduced the same notebook, and both hosts passed 402 tests. For the baseline I reused the previous notebook’s verified runs from the preceding maze release. The puzzle trial ran once per host at the same July 23 date, for 30 game seconds per game. Race and maze values are displayed points. The Cavebots value is the last observed battle time, and the flight value is displayed cash. These are local practice measurements. [Original control runs](../../../../decision-timing/maze-room-lifetime/) · [Qualification](qualification.json) · [Installed notebooks](selection.json)

| Host and notebook | Replies | Racing | Maze | Cavebots | Flight cash |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mac, parent | 596/596 | 169 | 20 | ≥29.0 s | $540 |
| Mac, puzzle reader | 596/596 | 169 | 20 | ≥29.0 s | $540 |
| Linux, parent | 596/596 | 169 | 20 | ≥29.0 s | $550 |
| Linux, puzzle reader | 596/596 | 169 | 20 | ≥29.0 s | $550 |

[Mac receipts](mac-public/) · [Linux receipts](linux-public/) · [Frozen trial notebook](candidate.ipynb) · [Release criteria](protocol.md)

## Reproduce the checks

With Python 3.11 or newer, Pillow, NumPy, Polars, FFmpeg and English Tesseract, run these commands in this directory. The optional last command takes the organizer’s Python kit and repeats the full notebook decisions on the archived images.

```sh
python fresh_game.py --read-counters
python audit.py
python release.py
python check_movie.py
python replay_boards.py all candidate.ipynb /path/to/organizer-kit
```

To run a physical game on the SDCP guest, stage `fresh.json` as `protocol.json` and `candidate.ipynb` as `guarded.ipynb` in a fresh directory. Copy `play.py`, `play_guest.py`, `game_window.py` and `play_series.py` there. In the desktop Python environment, run `python play.py . /path/to/organizer-kit`. [Desktop controller](../play.py) · [Input runner](../../../play_guest.py) · [Game window](../../../game_window.py) · [Board locator](../../play_series.py)

The first launch here stopped on a missing desktop Python dependency before creating a game window. Loading the desktop environment allowed the first board attempt to run.
