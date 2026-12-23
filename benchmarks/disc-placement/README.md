# Playing Reversi from the board

The current contest notebook saw the same four opening discs for a full minute. It skipped all 299 decisions. The trial reads the board colors, finds a legal capture and waits for the opponent's reply to appear before making its next move. Both entrants get the same instructions, camera and controls. The organizer withholds the game title.

Two independently authored games are pinned in [courses.json](courses.json). Start with [trineutron/othello](https://github.com/trineutron/othello), then play the frozen notebook on [fuyu77/reversi](https://github.com/fuyu77/reversi) with different wording and a different window size. Play one minute per entrant. Count a placement when a subsequent image shows the added disc. Verify the pictured board at the end. A gateway acknowledgment alone measures input delivery.

Select the trial only if it advances beyond the released entrant on both games, completes a round on each, wins or draws at least once, and delivers all 299 decisions per game with no errors or drops. Also require the same controls on the four recorded public practice games, passing installed source tests and both Kaggle save layouts. Keep an incomplete game in the results.

The [notebook identities](builds.json), [reproducible source package](package.json), [implementation patch](planner.patch) and [focused tests](test_disc_board.py) identify the trial before the second game. The board rules, camera geometry and legal outcomes come from visible board positions and the supplied instructions.

The second game's first camera cuts off the right and bottom of its board at the registered 690 × 740 size. For a separate check, rerun that exact practice seed and both frozen notebooks at 1,000 × 900. Change only the viewport with `stage.py --viewport 1000 900`. The original comparison keeps its original result.
