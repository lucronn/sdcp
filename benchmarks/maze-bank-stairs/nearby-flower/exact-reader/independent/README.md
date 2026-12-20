# Two independent maze boards

| November 11 | Installed | Candidate |
| --- | ---: | ---: |
| Highest pictured score | 3,692 | 744 |
| Floor at that score | 52 | 24 |
| Decisions delivered | 2,999 / 2,999 | 2,994 / 2,999 |

The first 380 pictures and moves matched. Among the 304 changed pictures in that stretch, median round-trip time was 11.15 ms for the installed player and 14.83 ms for the candidate. Five later turns went missing after a single 1,010 ms reply. Both November games finished ten minutes. The candidate missed the selection threshold. [Verified November pair](november.json) · [Installed player's record](mac/november-selected.tar.xz) · [Candidate's record](mac/november-trial.tar.xz)

On its first life the candidate entered floor 12 with two more charge than the installed player. On floor 13 it had 12 charge with a battery four clear steps to its left and the stairs 14 steps away. It went down. All 12 subsequent arrows were accepted, and its charge fell to zero in 4.8 game seconds. The fixed pickups visible in that picture still left it short of the stairs. [Re-read the peak and depletion pictures](first_life.py) · [Measured distances and moves](november-first-life.json)

The installed notebook and the candidate each get one ten-minute game on each board. November runs the installed player first. June reverses the order. The organizer seed, opening walls and pictured date identify each pair. The peak score comes from the original game image. [Registered selection rule](protocol.md)

The timing comparison uses consecutive deliveries up to the first difference in picture, move or delivery. The two notebooks must see the same previous picture and current picture and choose the same move. The report separates changed pictures from exact repeats and leaves out the first observation. These are gateway round-trip times from the ordinary games. They include time outside the board reader. This descriptive comparison was added during the first pair and does not change the registered decision.

Run `python games.py verify november` or `python games.py verify june` to check a completed pair against its original archives. The verifier reads the date and floor from both opening JPEGs, re-reads each score picture and reconciles the organizer counts with the ordered controller replies.
