# Learning what a click changes

The next player solved both 4 × 4 games. A later change to the grid reader solved all three registered 5 × 5 games, including the opening on which the cursor had stopped it. [4 × 4 results](animated-flips/) · [5 × 5 replay and predictions](split-grid-lines/)

The selected contestant watched a real tile puzzle and waited. The trial read the game's instruction to light up every square, clicked a tile and watched which squares changed. On the first registered board it lit all nine squares in ten clicks. The game displayed “COMPLETED! Moves: 10.” [Original completion message](3x3/status-after.png) · [Every click and the pictures it saw](3x3/take1.tar.gz)

| Registered board | Clicks | Squares lit at the end | Game outcome |
| --- | ---: | ---: | --- |
| 3 × 3, fixed neighbors | 10 | 9 of 9 | Completed |
| 4 × 4, random neighbors | 32 | 7 of 16 | Reached the click limit |
| 5 × 5, random neighbors | 0 | 9 of 25 | Could not read the grid |

The 4 × 4 player lost 13 learned moves while a tile flip was animating. On the 5 × 5, the cursor covered the top of one interior grid line. SDCP returned 14 waits. The selected contestant also waited on every opening picture. I retained the original attempts and registered fresh seeds to test both failures. [4 × 4 status](4x4/status-after.png) · [5 × 5 status](5x5/status-after.png) · [Tests for the next trial](animated-flips/protocol.json)

The trial received the printed instructions, an image of the board, a clock and an input receipt. It learned the effect of each move from the pictures after its own clicks. The host chose a bounded crop around the visible board and issued each requested click through the desktop VM's physical input service. On the 5 × 5 I set the crop from the viewer because the automatic locator failed. The contestant received no seed or solution. These boards come from Simon Tatham's Flip, independently of the organizer's practice games. [Play Flip](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/js/flip.html) · [Frozen protocol and board identifiers](protocol.json)

The development board came before the three registered games. Its first run lost the fully visible crop after ten clicks. A repeat waited for a clear crop and finished in 20. The contestant was frozen before the registered boards opened. [Interrupted development run](development/interrupted.tar.gz) · [Completed repeat](development/finished.tar.gz) · [Frozen notebook and module identity](identity.json)

Run `python verify.py` with Pillow and NumPy to remeasure the tile fills and input receipts and replay the puzzle policy. Each board folder also contains the opening decisions returned by both full notebooks. With their extracted runtimes and the organizer's Python kit, `replay_participant.py` reproduces those decisions. [Measured results](external-results.json) · [Participant replay](replay_participant.py)

## Four official practice games

The first frozen puzzle player received **592 of 596 scheduled turns** on the Linux VM. Off Line showed 166 points, Blarglike 20 points, Cavebots kept its battle display for at least 29 seconds, and Asteroid Capitalist showed $550. Every returned action was accepted. The same-date selected notebook had received 594 turns, with 169 racing points and the same other three readings. The two runs had different missing observations. [First trial and its clocks](linux-circuit/results.json) · [Earlier selected run](../maze-next-refill/linux-control.json)

Two of the trial's missing turns followed the first racing reply. From request to reply took 465 ms. Of that, 159 ms passed before the contestant began, and 301 ms passed inside its call. The contestant thread used 22 ms of CPU in that interval. Run `python check_practice.py linux-circuit identity.json` to reconstruct the timings from the notebook and gateway clocks and reread the game outcomes. [Served contestant modules](linux-circuit/participant.json) · [Original organizer output](linux-circuit/submission.parquet)

The same frozen notebook received all **596 of 596** turns on the Mac, with zero input errors. It showed 169 racing points, 20 maze points, at least 29 seconds in Cavebots and $540 in Asteroid Capitalist. It remained a trial after the unfinished external boards and the four missing Linux turns. [Mac practice receipts](mac-circuit/results.json)
