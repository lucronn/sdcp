# A second route through the same sliding puzzle

On the original Mac puzzle, the previous player used **97 moves in 39.2 s**. The new player finished in **85 moves and 34.4 s**. At 7.0 seconds the candidate checked the same pictured board with the left column first. Its remaining plan went from 82 arrows to 68. [Watch the two original cameras](https://lucronn.github.io/sdcp/#replay-764a547fe564576b) · [Exact route changes](trace.json)

## First attempts

| Host and shuffle | Arrows, selected → candidate | Solved at, selected → candidate | Decisions out of 449 | Maximum reply, selected → candidate |
| --- | ---: | ---: | ---: | ---: |
| Mac · 631784 · development | 97 → 85 | 39.2 s → 34.4 s | 449 / 449 | 67 → 50 ms |
| Ubuntu · 631784 · development | 97 → 85 | 39.0 s → 34.2 s | 449 / 449 | 105 → 103 ms |
| Ubuntu · 735419 · fresh-a | 58 → 58 | 23.4 s → 23.4 s | 449 / 449 | 56 → 55 ms |
| Ubuntu · 982643 · fresh-b | 71 → 63 | 28.6 s → 25.4 s | 449 / 449 | 86 → 85 ms |

Both players solved the first unseen Ubuntu board in **58 moves**. On the second, the new player used **63 moves instead of 71** and finished **3.2 seconds sooner**. I selected the new notebook for contest practice. [Mac game](mac.json) · [Ubuntu games](ubuntu.json) · [Registered checks](qualification.json) · [Verified notebook download](selected-entry.json)

The ordinary player starts by working across a row. To try the other orientation, the candidate transposes the pictured squares and the destination of each tile, plans a legal finish, and maps the moves back. It checks after every eight camera-confirmed slides while more than twelve arrows remain. A replacement must save at least eight planned moves. The original opening arrow and the mapping from keyboard directions to actual tile motion are preserved. I chose the cadence and eight-arrow margin on three previously published boards. In that development replay, switching as soon as a route looked two moves shorter eventually cost two extra moves. [Planner patch](planner.patch) · [Regression tests](test_column_first.py) · [Frozen protocol](registration.md)

Each participant ran in its own organizer process. A separate reader labeled the digits using a solved reference, verified each adjacent swap against the accepted arrow and checked subsequent pictures for a persistent solution. The evaluation replay restored all 449 original Mac candidate requests, including the image histories, and reproduced every recorded tool call. It independently followed both proposed routes to the ordered board at each comparison. On this replay, the 8 extra comparisons used 90 ms of Mac process CPU in total. [Replay code](trace.py) · [Native jobs](https://github.com/lucronn/sdcp/actions/runs/51985621271)

The candidate package passed 938 tests and rebuilt six native readers. Across the four standard games, all 596 pictures and all 596 controls matched the previous notebook on each host. Both hosts passed the game-clock and receipt checks. Ubuntu loaded the notebook using both the flat and nested save layouts. [Mac standard games](mac-stock.json) · [Ubuntu standard games](ubuntu-stock.json) · [Package identity](package.json)

## Reproduce

Use Python 3.12 and the [organizer requirements](../../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt). From this directory, run `python reproduce.py ubuntu fresh-a ./cache ./recount` to verify the downloaded archive and rescore the original cameras. Run `python qualification.py .` to repeat the release decision. For another live pair with the frozen participants, use `python run.py ./live fresh-a` with Playwright Chromium installed. [Notebook, source and recorded games](https://github.com/lucronn/sdcp/releases/tag/fifteen-column-route) · [File sizes and digests](archives.json) · [Issue 279](https://github.com/lucronn/sdcp/issues/279)
