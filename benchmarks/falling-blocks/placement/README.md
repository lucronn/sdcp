# Placing falling blocks

The old notebook placed 11 pieces on the first board and never filled a row. The trial placed 29 pieces and cleared eight rows in the same three minutes. On a second board with a new seed, viewport and control wording, it cleared eight more. [Watch the full three-minute comparison](three-minutes.mp4) · [Recheck both boards](games.json)

| Three-minute board | Rows cleared | Pieces placed | Empty cells covered at the end |
| --- | ---: | ---: | ---: |
| Original, previous notebook | 0 | 11 | 32 |
| Original, placement trial | 8 | 29 | 1 |
| New seed, previous notebook | 0 | 7 | 19 |
| New seed, placement trial | 8 | 24 | 1 |

At 40.05 seconds on the first board, a green piece filled the rightmost gap. The game had already drawn all ten cells in that row in the preceding picture. On the second seed the first clear came at 34.65 seconds, when a piece filled two gaps. All 16 cleared rows can be reconstructed from the original pile, the piece at its final position and the field after the clear. [Every row and the squares that filled it](games.json)

![The starting pile, the green piece completing the row, and the board after the clear](first-row.png)

The trial uses the supplied controls and game pictures. It measures the grid, separates the moving piece from the pile, and scores possible landings by rows, holes and stack height. It sends one key and reads the next picture. In the new wording the previous notebook waited on all 899 turns. Gravity placed its seven pieces. Across the four games, every scheduled turn received a reply, no command was refused, and all four boards were still running at the time limit. The trial's 95th-percentile gateway reply took 4.48 ms on the original board and 4.53 ms on the new board. [Controller](falling_blocks.py) · [Registered comparison](https://github.com/lucronn/sdcp/issues/47) · [Frozen notebook](identity.json)

These local games used the public Kaggle organizer with Steven Lambert's unmodified falling-block game. It supplied no numeric score. Run `python check_games.py` with Pillow, NumPy and Polars to reproduce the table and confirm each row. Run `python render_game.py` to rebuild the comparison. [Game source and identities](source.json) · [Original control](control-original.tar.xz) · [Original trial](trial-original.tar.xz) · [Fresh control](control-fresh.tar.xz) · [Fresh trial](trial-fresh.tar.xz)

## Replaying three other games

I gave the served placement notebook the archived pictures, instructions and input receipts from ten minutes of Snake and two minutes each of Breakout and Pong. It returned the same move and parameters on all 2,999 Snake turns, all 599 Breakout turns and all 599 Pong turns. These counts cover those recorded games. [Replay results and archive hashes](replayed-other.json) · [Replay checker](replay_other.py)

## Why the previous notebook stayed installed

On Mac the two notebooks matched on all four ordinary games. Each received all 596 turns. On Linux the placement trial tied the race at 169 points, bought the same two cave buildings and stayed in battle for 21.2 seconds, up from 19.4. It fell behind in the maze and flight games. The registration allowed one paired repeat for each lower result. [First games on both hosts](ordinary.json) · [Repeat rule](https://github.com/lucronn/sdcp/issues/47#issuecomment-7874891977)

| Linux game | First game, previous → trial | Repeat, previous → trial | Repeat turns, previous → trial |
| --- | ---: | ---: | ---: |
| Maze points | 20 → 16 | 20 → 20 | 149 → 146 |
| Flight earnings | 550 → 510 | 550 → 540 | 149 → 145 |

The placement trial received 589 of 596 turns on Linux in the first four games. The previous notebook received 591. Both hosts passed 350 tests. Flight earnings were still lower on the repeat, so I kept the previous notebook on both hosts. Each retained copy then answered all 29 turns and scored one point in a fresh six-second maze. [Qualification](qualification.json) · [All four repeat recordings](repeats/) · [Active notebooks and fresh maze games](selection.json)

On a third seed the trial cleared 17 rows and lasted 8:16, missing its 20-row target. The previous notebook cleared zero and lasted 3:01. [Ten-minute chart and both losses](endurance/)

On that same seed, a player that waited for its first rotation to appear cleared 32 rows and survived the full ten minutes. The two controllers first made a different decision at 33.20 seconds. [Watch the two games side by side](rotation/rotation-replay.mp4) · [Check the rotation experiment](rotation/)
