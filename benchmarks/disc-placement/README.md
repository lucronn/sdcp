# Playing Reversi from the board

The selected contest notebook saw the same four opening discs for a full minute. It skipped all 299 decisions. The trial reads the board colors, finds a legal capture and waits for the opponent's reply to appear before making its next move. Both entrants get the same instructions, camera and controls. The organizer withholds the game title.

## Measured outcomes

| Practice game and viewport | Released | First trial | Toolbar revision |
| --- | --- | --- | --- |
| trineutron/othello, 900 × 820 | 299 skips, 2–2 | Four legal opening clicks across restarts. No pictured flip | — |
| fuyu77/reversi, 690 × 740 | 299 skips | 298 skips | 299 skips |
| fuyu77/reversi, 1,000 × 900 | 299 skips, 2–2 | 299 skips, 2–2 | **Black won 56–8** |

The larger window used the same organizer seed as the smaller one. At full size, the revised reader recognized the board above the row of buttons. It made **31** legal placements, and the game made **29** replies. The independent [frame audit](assess.py) matched all 60 moves to the original pictures. The final position appeared 18.3 game seconds after the start. The notebook answered all 299 scheduled decisions and the organizer recorded zero dropped or refused inputs. [Play the 16-second comparison](reversi.mp4) · [Turn-by-turn results](results.json)

The original narrow window hid 15 square centers. The separately authored development game stopped producing frames during its opponent's time-limited search. The organizer restarted the browser three times, recorded three dropped inputs and ended the trial after 16.7 of 60 requested game seconds. Its last observed board still read 2–2. The original narrow trial missed one of 299 scheduled observations. Neither trial met the two-game promotion condition.

The first trial passed 754 source tests. The toolbar revision passed 755, reproduced 1,046 decisions across the four public practice games, and wrote the expected file under both Kaggle mount layouts. These are local practice outcomes. [Hosted package and saves](https://github.com/lucronn/sdcp/actions/runs/51396757423) · [Public-game controls](window/public-controls.json) · [Both saves](window/ubuntu-saves.json) · [Downloads and original cameras](https://github.com/lucronn/sdcp/releases/tag/reversi-visible-board-study)

## Registered comparison

Two independently authored games are pinned in [courses.json](courses.json). Start with [trineutron/othello](https://github.com/trineutron/othello), then play the frozen notebook on [fuyu77/reversi](https://github.com/fuyu77/reversi) with different wording and a different window size. Play one minute per entrant. Count a placement when a subsequent image shows the added disc. Verify the pictured board at the end. A gateway acknowledgment alone measures input delivery.

Select the trial only if it advances beyond the released entrant on both games, completes a round on each, wins or draws at least once, and delivers all 299 decisions per game with no errors or drops. Also require the same controls on the four recorded public practice games, passing installed source tests and both Kaggle save layouts. Keep an incomplete game in the results.

The [notebook identities](builds.json), [reproducible source package](package.json), [implementation patch](planner.patch) and [focused tests](test_disc_board.py) identify the trial before the second game. The board rules, camera geometry and legal outcomes come from visible board positions and the supplied instructions.

The second game's first camera cuts off the right and bottom of its board at the registered 690 × 740 size. For a separate check, rerun that exact practice seed and both frozen notebooks at 1,000 × 900. Change only the viewport with `stage.py --viewport 1000 900`. The original comparison keeps its original result.
