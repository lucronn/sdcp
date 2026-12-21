# Steering a falling piece

I gave the same Tetris game to a player that knew how to press Space and one that could also find the court and steer. Each comparison uses the same seed, viewport, written controls and 30-second contest clock. The film plays the original game pictures at twice game speed. [Watch all four boards](https://lucronn.github.io/sdcp/#milestone-steering-a-falling-piece) · [Experiment record and prospective freezes](https://github.com/lucronn/sdcp/issues/81)

| Board | Player and original run | Confirmed sideways moves | Pieces landed | Rows cleared | Decisions |
| --- | --- | ---: | ---: | ---: | ---: |
| A · 1024 × 768 | [Start key only](../blocks-trial/game.tar.gz) | 0 | 2 | 0 | 148/149 |
| A · 1024 × 768 | [First court reader](A-trial/game.tar.gz) | 4 | 3 | 0 | 149/149 |
| A · 1024 × 768 | [Follow the next piece](next-piece/A-trial/game.tar.gz) | 33 | 5 | 0 | 149/149 |
| A · 1024 × 768 | [Use square spacing](square-pitch/A-trial/game.tar.gz) | 53 | 5 | 1 | 149/149 |
| A · 1024 × 768 | [Fit the pictured shape](picture-fit/A-trial/game.tar.gz) | 53 | 5 | 1 | 149/149 |
| B · 800 × 720 | [Start key only](B-start-only/game.tar.gz) | 0 | 2 | 0 | 149/149 |
| B · 800 × 720 | [First court reader](B-trial/game.tar.gz) | 0 | 2 | 0 | 145/149 |
| B · 800 × 720 | [Follow the next piece](next-piece/B-trial/game.tar.gz) | 0 | 2 | 0 | 149/149 |
| B · 800 × 720 | [Use square spacing](square-pitch/B-trial/game.tar.gz) | 36 | 6 | 0 | 149/149 |
| B · 800 × 720 | [Fit the pictured shape](picture-fit/B-trial/game.tar.gz) | 36 | 6 | 0 | 149/149 |
| C · 960 × 760 | [Start key only](C-start-only/game.tar.gz) | 0 | 2 | 0 | 149/149 |
| C · 960 × 760 | [Use square spacing](square-pitch/C-trial/game.tar.gz) | 0 | 2 | 0 | 149/149 |
| C · 960 × 760 | [Fit the pictured shape](picture-fit/C-trial/game.tar.gz) | 41 | 5 | 1 | 149/149 |
| D · 864 × 704 | [Start key only](D-start-only/game.tar.gz) | 0 | 2 | 0 | 148/149 |
| D · 864 × 704 | [Fit the pictured shape](picture-fit/D-trial/game.tar.gz) | 48 | 6 | 0 | 149/149 |

The final player landed its first piece in 5.85 to 6.05 seconds across the four runs.

The earlier corrections had different limits. The first reader steered the yellow square four times on the original board, then missed the next piece entering below the top row. The square-spacing version later cleared a row there at 24.45 seconds. On the third board its estimate changed from ten to nine columns when the orange piece fell. The nine-column grid covered 51% of the colored footprint. Ten columns covered 89%. The final player evaluates neighboring grids against that footprint and waits for the piece to move. [The row counter on two consecutive frames](square-pitch/first-row.jpg) · [Same original pictures and grid estimates](grid-evidence.json) · [Frozen change](picture-fit/falling_blocks.py.patch)

The three frozen notebooks share the start behavior from [the previous experiment](../). The court reader kept the existing landing planner. To use it on the textured board, it looked for a bordered field with four connected squares and waited to see them fall. The next revision recovered a new piece entering below the top row by watching four squares move above the settled pile. The final revision used the board width and the inferred column count to measure square spacing on both axes.

The first narrower-window setup followed a package symlink back to the original registry. Its pictures are 1024 × 768, and its seed is the original one. I archived that run separately, copied the organizer packages into the intended registry, and verified the actual viewport, seed and date for each matched pair. [Excluded setup recording](setup-original-size/game.tar.gz) · [Setup receipt](setup-original-size/gateway.json)

The scorekeeper sampled the centers of the ten by twenty squares against each empty opening picture. It credited a sideways move when all four squares shifted one column in the direction of a matching acknowledged arrow. For a placement it required the previous visible piece to reach the pile or floor, and the resulting pile to match the picture with the next piece. A line counts when removing a full row and shifting the remaining cells reproduces the new pile. Any missing pictures or unmatched spawns stay in the scorecard. [Independent scorer](score.py)

## Qualification

The five frozen versions returned the same 899 controls on the separate plain-board replay, including 586 keypresses. The final player passed 459 tests on the Mac. The moving-piece test included all seven standard shapes at three tile sizes. [Plain-board receipts](plain-board.json) · [Test output](picture-fit/tests.txt) · [What counted before each live trial](picture-fit/registration.md)

I selected the final player on my Mac. It met the four-board requirements, kept the Breakout start and brick hit, and matched all 596 controls and pictures and all four scores on the regular games. I repeated board D from the installed notebook before changing the default. [Selection](selection.json) · [Breakout](breakout-check.json) · [Regular circuit](public-games.json) · [Installed repeat](installed-check.json) · [Notebook and rebuildable source](https://github.com/lucronn/sdcp/releases/tag/pictured-tetris-court)

I also replayed the same recorded observations on the Mac, outside the timed games. On board A the median process CPU for the falling-block decisions went from **2477 ms to 208 ms** across 143 decisions. On B it went from **2196 ms to 221 ms** across 144. These totals cover reading the pictures and choosing controls. Each version had one warm-up and four measured passes, alternating which ran first. [All timings and input digests](reader-cpu.json) · [Timing script](time_reader.py)

## Reproduce the measurements

With Python 3.11 or newer, NumPy and Pillow installed, run `python score.py --check` and `python grid_evidence.py --check` from this directory. The score file links each verified move and placement to the original JPEG digests and frame times. The competition gateway reports no numeric score for these custom games. [Measurements](outcomes.json) · [Viewport, pitch and seed settings](cameras.json) · [Pinned upstream game source](../source.json)

To replay the live cases with the organizer’s competition ZIP, use `python prepare_kits.py competition.zip /tmp/tetris-cases` in this directory. For each case pass its registry, notebook, output directory and game key `blocks` to the [original recorder](../../unfamiliar-paddle/play.py). Use `--minutes .5` and the exact date and seed salt from [the camera settings](cameras.json).

The public Linux workflow rebuilds each frozen notebook in order from the [previous selected player](https://github.com/lucronn/sdcp/releases/tag/pictured-racing-road), then replays the older game through each module. The actual reconstruction commands are in [the workflow](../../../.github/workflows/nested-tetris-court.yml).
