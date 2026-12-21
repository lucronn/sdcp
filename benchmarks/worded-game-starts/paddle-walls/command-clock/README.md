# Giving the Breakout paddle its missing move

On the widest court in the previous study, the new notebook returned **14 balls in 30 seconds**. The previous one returned two. The installed player returned none. [Watch the three players on this court and a fresh one](the-next-paddle-move.mp4) · [Check the original evidence](outcomes.json)

## Five matched courts

Each cell lists the installed notebook, the previous research notebook and the revised timing, in that order.

| Court | Registered returns | Returns in the separate audit | Peak bricks gone | Pictured spare-icon drops | Revised decisions |
| --- | ---: | ---: | ---: | ---: | ---: |
| A | 2 / 4 / 13 | 2 / 11 / 14 | 5 / 15 / 13 | 2 / 0 / 0 | 149/149 |
| B | 0 / 6 / 10 | 0 / 11 / 13 | 3 / 16 / 17 | 2 / 0 / 0 | 149/149 |
| C | 0 / 4 / 13 | 0 / 5 / 14 | 3 / 12 / 15 | 2 / 2 / 0 | 149/149 |
| D | 0 / 2 / 14 | 0 / 3 / 14 | 3 / 12 / 16 | 2 / 2 / 0 | 149/149 |
| E | 2 / 2 / 5 | 2 / 11 / 13 | 4 / 15 / 16 | 2 / 0 / 0 | 149/149 |

Across the five boards the registered test counted **4, 18 and 55 returns** respectively. I selected the new notebook on my Mac after it repeated the fresh court with all 596 pictures and 149 controls matching. [Selection record](selection.json)

In the earlier keyboard Breakout, Pong and mouse Breakout replays, 447 of 447 controls matched. In four fresh regular contest games, 596 of 596 controls and 596 of 596 decision pictures matched the installed player. The source archive built the identical notebook, compiled all six native helpers and passed 466 tests. [Earlier controls](older-paddles.json) · [Four regular games](regular-games.json) · [Clean-source test output](portable-tests.txt)

| Native-resolution camera and controls | Installed | Previous research | Revised timing |
| --- | --- | --- | --- |
| A | [Original](../../block-court/breakout/game.tar.gz) | [Earlier](../enclosed-paddle/A-court/game.tar.xz) | [Revised](A-trial/game.tar.xz) |
| B | [Original](../B-installed/game.tar.xz) | [Earlier](../enclosed-paddle/B-court/game.tar.xz) | [Revised](B-trial/game.tar.xz) |
| C | [Original](../at-the-wall/C-installed/game.tar.xz) | [Earlier](../enclosed-paddle/C-court/game.tar.xz) | [Revised](C-trial/game.tar.xz) |
| D | [Original](../enclosed-paddle/D-installed/game.tar.xz) | [Earlier](../enclosed-paddle/D-court/game.tar.xz) | [Revised](D-trial/game.tar.xz) |
| E | [Original](E-installed/game.tar.xz) | [Earlier](E-research/game.tar.xz) | [Revised](E-trial/game.tar.xz) |

[Original pictures and controls from the installed repeat](E-repeat/game.tar.xz) · [Repeat comparison](installed-repeat.json) · [Installed-source test run](selected-tests.txt)

## When the paddle actually moves

I found 21 right or left key presses that started with no arrow key held. In all 21, the paddle was in the same place in the picture where the game accepted the press. In 20 it had moved by the following decision. One press was against the wall. At 3.60 seconds the player asked to go right. At 3.80 seconds the game accepted. At 4.00 seconds the paddle was 28 pixels farther right. [See the three pictures](one-command.jpg) · [Check all 21 presses](timing.json)

The old notebook treated the newest position as the result of the key that had just been accepted. The revision waits for the following picture to measure the speed. When it chooses a direction it allows for the move that's already queued. It can also hold the key for all 200 milliseconds between decisions on a verified keyboard court. [Frozen source change](paddle.patch) · [Notebook identities](identity.json)

## How the games were scored

Every court uses a 30-second game, identical openings and seeds for its three players, and the local organizer's 20 Hz game clock. The registered five-picture test counts a ball that descends to the paddle and then rises. Each court needs four returns, at least two more than the installed notebook, no extra verified misses and all 149 decisions. D also needs fewer visible drops in its spare-paddle icons than the previous research player. The scorecards include the separate connected-pixel count, every confirmed brick loss and the actual JPEG hashes for each crossing. [Criteria frozen before play](registration.md) · [Public timestamp](https://github.com/lucronn/sdcp/issues/82#issuecomment-7909409106)

The fresh board E rendered a larger court inside its window. The original referee stopped at its opening-picture geometry check. Both the spacing and height of the painted rails grew by exactly 17/14. I recorded that measurement before scoring E. The referee now maps the E pictures to the original court coordinates by selecting the nearest original pixel. On A–D the two methods give byte-identical opening pictures. The five brick rows, three spare-paddle indicators and both rails landed at the reference positions on E. [Public camera note](https://github.com/lucronn/sdcp/issues/82#issuecomment-7909472917) · [Camera calibration](camera.py) · [Independent checks](test_camera.py)

## Reproduction

With Python 3.11+, NumPy, Pillow and Polars, run `python compare.py --check`, `python timing.py --check`, `python -m unittest test_camera.py`, `python circuit.py --check` and `python selection.py --check`. The checkers read the original compressed game archives and verify the JPEGs against their hashes.

To rebuild the notebook, download the [previous research notebook](https://github.com/lucronn/sdcp/releases/download/pictured-paddle-walls/sdcp-contest.ipynb) and run `python ../../../unfamiliar-paddle/pointer/build.py previous.ipynb player.ipynb --patch-folder .`. The [new notebook and complete source](https://github.com/lucronn/sdcp/releases/tag/paddle-command-clock) are also available.

For the source build, extract `practice-source.tar.gz` to an empty directory and run `python build_submission.py player.ipynb` there. With the organizer SDK on `PYTHONPATH` and the practice dependencies installed, `python -c "from build_submission import native_build_cell; exec(native_build_cell()); assert all(results.values())"` compiles the six native helpers. Then run `python -m unittest discover -s tests`.

To rerun the clocked games, use `python prepare.py competition.zip /tmp/breakout-courts`, then pass each registry and notebook to the [practice recorder](../../../unfamiliar-paddle/play.py) with game key `bricks` and `--minutes .5`. The [A–D dates and salts](../score.py) and [fresh E settings](compare.py) identify the five openings.
