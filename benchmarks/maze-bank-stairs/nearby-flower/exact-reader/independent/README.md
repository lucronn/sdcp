# Two independent maze boards

The installed player won both ten-minute comparisons and stays selected on Mac and Linux.

| Board | Installed peak | Candidate peak | Decisions delivered, installed / candidate |
| --- | ---: | ---: | ---: |
| November 11 | 3,692 on floor 52 | 744 on floor 24 | 2,999 / 2,994 |
| June 15 | 9,828 on floor 84 | 9,744 on floor 84 | 2,999 / 2,999 |

![Four ten-minute score histories from the original delivered turns](score-races.png)

June came down to one nutrient. On floor 84 the installed player had 117 and the candidate had 116. The score is floor × nutrients. Both players completed the full schedule with zero action errors, refusals or drops. The first 965 pictures and moves matched. [June verification](june.json) · [Installed game](mac/june-selected.tar.xz) · [Candidate game](mac/june-trial.tar.xz)

At the first different move on each board, the candidate kept a route to the stairs with two charge left using the batteries visible at that moment. The installed player's move left at best zero on those routes. On June the candidate reached the next floor 2.6 seconds earlier, with one fewer nutrient. The two losses ended this candidate’s qualification before the July and September regressions and the reserved December comparison. [First different moves and stationary route calculations](fork-charge.json) · [Selection and run order](selection.json)

The first 380 pictures and moves matched. Among the 304 changed pictures in that stretch, median round-trip time was 11.15 ms for the installed player and 14.83 ms for the candidate. Five later turns went missing after a single 1,010 ms reply. Both November games finished ten minutes. The candidate missed the selection threshold. [Verified November pair](november.json) · [Installed player's record](mac/november-selected.tar.xz) · [Candidate's record](mac/november-trial.tar.xz)

On its first life the candidate entered floor 12 with two more charge than the installed player. On floor 13 it had 12 charge with a battery four clear steps to its left and the stairs 14 steps away. It went down. All 12 subsequent arrows were accepted, and its charge fell to zero in 4.8 game seconds. The fixed pickups visible in that picture still left it short of the stairs. [Re-read the peak and depletion pictures](first_life.py) · [Measured distances and moves](november-first-life.json)

## Would going straight to the battery fix it?

I checked twelve archived ten-minute games. Once per life and floor, I took the first acknowledged legal arrow with at most 12 charge, a fixed battery within four affordable walking steps, and no route to the stairs using the pictured fixed pickups. There were **22 eligible recorded choices**. Five distinct pictures and arrows led away from the nearest battery. Repeated pictures and arrows from paired notebooks count once below. [Every eligible turn and its later outcome](battery-choices.json) · [Recompute from the twelve original game archives](battery_choices.py)

| Board and floor | Charge | Steps to nearest battery | Arrows until food | What happened |
| --- | ---: | ---: | ---: | --- |
| February 23, floor 9 | 8 | 4 | 2 | Reached floor 10 |
| April 24, floor 37 | 8 | 4 | 3 | Reached floor 38 |
| April 24, floor 72 | 12 | 3 | 2 | Reached floor 73 |
| July 23, floor 50 | 4 | 3 | 3 | Reached floor 51 |
| November 11, floor 13 | 12 | 4 | None before depletion | Charge ran out |

These four successful departures would also change under a rule that always takes the nearby battery. Before the fourth arrow on November 11, the player still had nine charge and the nearest battery was seven walking steps away. The November starting JPEG is retained. The other four starting boards come from the recorded tile grids, with their picture hashes, acknowledged arrows and later floor transitions.

I played that fourth arrow in the organizer. The trial collected the battery and lasted 2.4 seconds longer on its first life. Both first lives ended on floor 13 with 234 points. [Earlier turn, pictured refill and remaining route](late-return/)

Each notebook played one ten-minute game per board. The installed player went first in November and second in June. The organizer seed, opening walls and pictured date identify each pair. The peak score comes from the original game image. [Registered selection rule](protocol.md)

The timing comparison uses consecutive deliveries up to the first difference in picture, move or delivery. The two notebooks must see the same previous picture and current picture and choose the same move. The report separates changed pictures from exact repeats and leaves out the first observation. These are gateway round-trip times from the ordinary games. They include time outside the board reader. This descriptive comparison was added during the first pair and does not change the registered decision.

Run `python games.py verify november` or `python games.py verify june` to check a completed pair against its original archives. The verifier reads the date and floor from both opening JPEGs, re-reads each score picture and reconciles the organizer counts with the ordered controller replies.
