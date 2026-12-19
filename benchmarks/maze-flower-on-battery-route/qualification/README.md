# Can the April maze player replace the installed contestant?

Mac delivered all 596 moves in each four-game circuit. The two runs matched on every game picture and command. Linux delivered 593 moves in ordinary practice and 592 with the extra clocks. I kept the installed contestant. [All four circuits and the selection decision](results.json)

| Host and timing | Moves out of 596 | Racing points | Maze points | Cave survival observed | Flight earnings |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mac, ordinary | 596 | 169 | 20 | ≥29 s | $540 |
| Mac, profiled | 596 | 169 | 20 | ≥29 s | $540 |
| Linux, ordinary | 593 | 169 | 20 | ≥29 s | $510 |
| Linux, profiled | 592 | 167 | 20 | ≥27.8 s | $550 |

The installed Linux control had shown 169 racing points, 20 maze points, at least 29 seconds in Cavebots and $550 in flight. In the profiled trial, two missed turns followed waits of 146 and 196 ms between the callback finishing and the gateway getting its reply. One other miss followed a 184 ms wait before the callback started. With profiling off, Linux still missed two maze moves and one flight move. Across the two Linux circuits, 44 scheduled turns shared both the same game picture and the same command. [Profiled Linux clocks](linux/profiled/clocks.json.gz) · [Ordinary Linux game](linux/ordinary/circuit.json.gz) · [Installed Linux control](../../maze-next-refill/linux-control/)

The trial previously scored 10,115 on April 24, 4,266 on July 23 and 1,700 on a fresh May 13 board on Mac. The selection runs here use the same frozen notebook in four games on each machine. Each game schedules 149 moves over 30 game seconds. The older April 17 and September 16 boards each schedule 2,999 moves over ten game minutes. [Earlier games and original pictures](../) · [Registered run order and thresholds](protocol.json)

On April 17 the trial tied the installed player at **352**. All 2,999 pictures and commands matched. On September 16 it tied at **1,504** and delivered 2,999 of 2,999 moves. The archived installed run delivered 2,998. Their first 1,034 pictures and commands matched. The two boards met their registered score and delivery thresholds. [April score picture](mac/2026-04-17/pictures/e428df27fac24a8140622552c7a102457f3ed7ed01469a7008dee69cdf6ed2b0.jpg) · [September score picture](mac/2026-09-16/pictures/7a12b5e84c1ba1cfaa3a33654a3fcad07554634cacf2317b57f7eeea7880ef78.jpg)

The two settings differ by one practice flag. Ordinary practice records the game’s pictures, commands and replies. Profiled practice also records clocks around the player’s decision. Mac ran ordinary first. Linux ran it second. Both used the organizer’s regular deadlines and one rendering thread. [Original runner](run_games.py)

Run `python check.py` with Pillow, NumPy and Polars to reproduce the results. The check reads the original game reports, Parquet submissions, command receipts and pictured scores. With profiling enabled, it also joins each callback to the gateway's timestamps and checks the intervals against the measured round trip. [Verification code](check.py)
