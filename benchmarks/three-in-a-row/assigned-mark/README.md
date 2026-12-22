# Playing second in tic-tac-toe

The previous contest notebook could play X. When the instructions assigned O, it stayed on the mark selector for the whole game. The candidate reads which side it has been assigned, checks the two pictured symbols, selects O and waits for the highlight to move. It considers a board move only once the picture shows a legal turn for its side.

| Instructions | Previous notebook | Candidate |
| --- | --- | --- |
| One round as O, 960 × 800, 30 seconds | 0 moves | 1 draw at 10.7 seconds |
| Multiple rounds as O, 440 × 760, 45 seconds | 0 moves | 4 draws; the fifth round was underway at the cutoff |

In the first game, X took the center. At **4.6 seconds** the candidate played top middle to block a win down the middle column. It blocked two more winning moves and made no further clicks after the draw. On the smaller screen, the game displayed draws at 9.95, 20.0, 30.7 and 40.6 seconds. The last click in the unfinished round was accepted at the next decision; the camera ended before it showed the new O.

On native Ubuntu x86-64 the fresh instructions said “You play as circles”. The previous release stayed on the menu again. The candidate selected O, answered the opening X, and the game showed a draw at **9.6 seconds**. It stopped after that round as requested. Both contestants received all 149 decisions. The final position was the same as the wide Mac draw. [Ubuntu cameras and results](linux-results.json) · [Fresh Linux brief](linux-case.json) · [Hosted game](https://github.com/lucronn/sdcp/actions/runs/51124092814)

The opponent, difficulty and game files were the same for the two notebooks. The organizer withheld the title and genre and supplied the camera, controls and written goal. January and April are fixed dates on the practice clock. The two registrations use different seeds and descriptions. [Game source](https://github.com/ramazancetinkaya/tictactoe/tree/df1837f5bd76d963f95328644b832daffd602895) · [First-attempt protocol](registration.md) · [Exact briefs](cases.json) · [Issue and frozen candidate](https://github.com/lucronn/sdcp/issues/139)

## Verify or replay the games

Download `board-cameras.tar.zst` from the [release](https://github.com/lucronn/sdcp/releases/tag/pictured-second-player). Extract it to a directory and run `python verify.py /path/to/cameras` from this folder. The verifier checks all four JPEGs in each organizer packet against their recorded hashes. It joins the actual clicks to the pictured board, checks whose turn it was and reads the final position immediately before each result panel. An independent comparison of the three scoreboard digits checks which counter changed. The verifier's first pass missed the X control's diagonal because the game highlights and inverts winning squares. It now checks those three highlighted glyphs, then corroborates the winning line against the score counter. The original games were preserved.

Run `python film.py /path/to/cameras comparison.mp4` to render the original 20 Hz cameras side by side at normal game speed, sampled at 10 Hz. To reproduce live play with the upstream game and the organizer, use `python build.py /tmp/assigned-mark`, then `python play_case.py /tmp/assigned-mark wide`. Repeat with `narrow` and `original`. To verify the Ubuntu game, extract `linux-board.tar.zst` and run `python verify.py /path/to/archive/pair --registry linux-case.json`. The comparison scripts use the organizer dependencies in the [hosted workflow](../../../.github/workflows/assigned-board-mark.yml).

## Released notebook

The packaged and installed source each passed **600 tests**. Both Linux save layouts wrote the expected placeholder. On the four standard 30-second games, every one of the **596 decisions and decision pictures** matched the parent, as did the four pictured results. [Download the notebook, source and original comparisons](https://github.com/lucronn/sdcp/releases/tag/pictured-second-player) · [Asset checksums](release-assets.json) · [Stock and save results](compatibility.json) · [Installed tests](installed-tests.txt) · [Linux qualification](https://github.com/lucronn/sdcp/actions/runs/51122510824)
