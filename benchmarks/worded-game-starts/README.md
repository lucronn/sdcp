# Starting two games from rewritten instructions

I gave the selected player and a frozen revision the same two games for 30 seconds each. Both briefs explained how to start. Neither named the game. The original player spent all 30 seconds on each title screen. The revision requested Space once in each game, at 1.0 seconds. [Watch the 30-second comparison](https://lucronn.github.io/sdcp/#milestone-starting-tetris-and-breakout) · [Registered criteria](registration.md) · [Experiment issue](https://github.com/lucronn/sdcp/issues/80)

| Game | First confirmed movement | First confirmed outcome | Scheduled decisions answered |
| --- | --- | --- | --- |
| Tetris, original | None | None | 149 of 149 |
| Tetris, revision | 1.85 s | Piece landed at 12.60 s | 148 of 149 |
| Breakout, original | None | None | 149 of 149 |
| Breakout, revision | 3.45 s | Brick gone across four pictures at 4.65 s | 149 of 149 |

In Tetris the revision pressed Space and let gravity do the rest. In Breakout it also issued 13 paddle commands. The ball removed a brick that was present in both opening pictures. A new rack appeared later. These times come from the displayed playfield. The custom games supply no numeric score through the organizer. [Picture measurements](results.json) · [Scoring code](results.py)

I kept the previous notebook selected on my Mac. The revision passed 452 tests, but missed the Tetris decision at 12.2 seconds. The preceding reply arrived after the game had rendered that decision frame. The video marks the four missing pictures. I stopped qualification there. [Test run](tests.txt) · [Selection record](selection.json) · [Tetris gateway record](blocks-trial/gateway.json)

## Check the result

The four archives contain the original JPEG observations, their times, the submitted controls, the gateway receipts and the organizer’s result. The film shows both players at twice game speed. Each pair uses the same upstream revision, viewport, practice date, seed and control wording. [Game versions and controls](games.json) · [Pinned source inventory](source.json)

| Original game | Original player | Revision |
| --- | --- | --- |
| [JavaScript Tetris](https://github.com/jakesgordon/javascript-tetris/tree/e5c0c42f7dac0f3514a55eff656c6e22e95d68ed) | [Download original pictures and turns](blocks-installed/game.tar.gz) | [Download revised run](blocks-trial/game.tar.gz) |
| [JavaScript Breakout](https://github.com/jakesgordon/javascript-breakout/tree/eed59e2affa9423b93d2ac8ff93061bb88b33284) | [Download original pictures and turns](bricks-installed/game.tar.gz) | [Download revised run](bricks-trial/game.tar.gz) |

With Python 3.11 or newer, Pillow and NumPy installed, run `python results.py --check`. The reader samples the centers of the 200 Tetris squares. It credits a placement when the blocks remain at the bottom as a new piece enters at the top. In Breakout it tracks the dark ball across three distinct positions and requires a brick to be missing from four successive pictures. These fixed screen regions belong to the scorekeeper. The player receives the original pictures and written controls. [Frozen contestant change](agent.py.patch)

A fresh player also received eight consecutive observations from each moving game. It sent zero start keys on those observations or on opening pictures paired with negated, restart-only or conflicting instructions. [All inputs and replies](opening-checks.json) · [Replay those checks](check_openings.py)

To rebuild the frozen trial, download the [previous notebook](https://github.com/lucronn/sdcp/releases/download/pictured-racing-road/sdcp-contest.ipynb) and run `python rebuild.py sdcp-contest.ipynb trial.ipynb`. To reproduce the games, use `prepare.py` with the organizer’s competition ZIP, then run the [practice recorder](../unfamiliar-paddle/play.py) once per notebook and game with `--minutes .5 --day 2026-12-21`. [Notebook and source digests](identity.json)
