# Public game controls

Each notebook played each of the three non-racing games for 30 seconds on a fresh native Ubuntu runner. Both saw the same 447 decision pictures, chose the same 447 actions and reproduced all of them through their recorded organizer requests. Each game rendered 600 frames. The participant received 596 pictures through decision 149. There were 148 follow-up receipts per game. The organizer’s native reply count includes the last decision.

| Public game | Release | Trial | Matched decisions | Original scorecards |
| --- | ---: | ---: | ---: | --- |
| Blarglike | 15 points | 15 points | 149/149 | [Release](selected-blarglike.json) · [Trial](trial-blarglike.json) |
| Cavebots | ≥29 seconds | ≥29 seconds | 149/149 | [Release](selected-cavebots.json) · [Trial](trial-cavebots.json) |
| Asteroid Capitalist | $540 | $540 | 149/149 | [Release](selected-asteroid_capitalist.json) · [Trial](trial-asteroid_capitalist.json) |

The Cavebots battle was still running at the last observation. Its time is a lower bound. The numbers above come from the photographed HUD and the practice scorer. The public gateway supplied a null raw score and a 0.0 placeholder for all six games. [Official run](https://github.com/lucronn/sdcp/actions/runs/52067766459) · [Full-course registration](../full-course.md)

The audit restores every serialized request, checks the original JPEG bytes and verifies each receipt’s command, execution time and following observation. It checks the native reply and draw counts, input timeouts and restarts. For Off Line it reads the score and stripe on every delivered picture, tallies transitions from racing to the result screen and checks the retained peak photograph. [Audit](../audit_game.py) · [Comparison](../compare_full.py)
