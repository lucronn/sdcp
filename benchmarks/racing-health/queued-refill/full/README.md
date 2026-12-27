# The ten-minute race

I kept **faint-piece-colors** selected. The released player scored **3,530** against the revision's **3,529** on the unmodified Off Line course. Both finished the full ten minutes without crashing. I had set a lower score as a reason to keep the release. [Registered comparison](../full-course.md) · [Decision for all four games](qualification.json) · [First native runs](https://github.com/lucronn/sdcp/actions/runs/52067766459)

![The two cars on the scoring stripe at four matched times, including both final scores](score-photos.png)

At 17.80 seconds, the notebooks made their first different move on the same image. The revised player got back to green four frames earlier. The release regained five frames at 68.60 seconds. The last reversal came at 542.90 seconds, when the release stayed green for seven frames while the revision went purple. Over the entire race the release spent **11,745 frames on green** and the revision spent **11,743**. That's a difference of 0.10 seconds. The players made 402 different decisions after their paths diverged, including the first changed move. [All 69 intervals](stripe-difference.json) · [Image hashes and scores](score-photos.json) · [Comparison script](../compare_stripes.py)

Each notebook answered 2,999 requests. Each run has 2,998 follow-up receipts and the organizer counted all 2,999 replies. Each renderer drew 12,000 frames, with 11,996 delivered by the final request at 599.8 seconds. I read the score and checked for crashes on every delivered frame. [Release camera audit](selected-off_line.audit.json) · [Revision camera audit](trial-off_line.audit.json) · [Release scorecard](selected-off_line.json) · [Revision scorecard](trial-off_line.json)

The revision discounted a blue square 24 times. In 13 cases the pictured fill rose at least 15 percentage points before the next command. Eight started less than 15 points from full and one lost a car reading. The remaining two rose 11.9 and 14.7 points, below the threshold. The same check on the shorter courses had passed all eight times. [All 24 events and their following pictures](long-pickups.json) · [Measurement rule](../pickup-check.md)

The paired archive stores both original games, including JPEGs, serialized request records, decisions, scores and replay checks. After extracting it, run `python compare_stripes.py PAIR_DIR INSTALLED_SOURCE ORGANIZER_KIT` from the parent directory. Use `python audit_game.py PAIR_DIR/trial/off_line full/trial-off_line.json ORGANIZER_KIT INSTALLED_SOURCE` to verify one game. Substitute `selected` for `trial` to check the release. [Both ten-minute cameras](https://github.com/lucronn/sdcp/releases/download/queued-racing-refill/ubuntu-pair-off_line.tar.gz) · [Archive digest](ubuntu-pair-off_line.tar.gz.json)

## Public game controls

Each notebook played each of the three non-racing games for 30 seconds on a fresh native Ubuntu runner. Both saw the same 447 decision pictures, chose the same 447 actions and reproduced all of them through their recorded organizer requests. Each game rendered 600 frames. The participant received 596 pictures through decision 149. There were 148 follow-up receipts per game. The organizer’s native reply count includes the last decision.

| Public game | Release | Trial | Matched decisions | Original scorecards |
| --- | ---: | ---: | ---: | --- |
| Blarglike | 15 points | 15 points | 149/149 | [Release](selected-blarglike.json) · [Trial](trial-blarglike.json) |
| Cavebots | ≥29 seconds | ≥29 seconds | 149/149 | [Release](selected-cavebots.json) · [Trial](trial-cavebots.json) |
| Asteroid Capitalist | $540 | $540 | 149/149 | [Release](selected-asteroid_capitalist.json) · [Trial](trial-asteroid_capitalist.json) |

The Cavebots battle was still running at the last observation. Its time is a lower bound. The numbers above come from the photographed HUD and the practice scorer. The public gateway supplied a null raw score and a 0.0 placeholder for all six games. [Official run](https://github.com/lucronn/sdcp/actions/runs/52067766459) · [Full-course registration](../full-course.md)

The audit restores every serialized request, checks the original JPEG bytes and verifies each receipt’s command, execution time and following observation. It checks the native reply and draw counts, input timeouts and restarts. For Off Line it reads the score and stripe on every delivered picture, tallies transitions from racing to the result screen and checks the retained peak photograph. [Audit](../audit_game.py) · [Comparison](../compare_full.py)

I kept the two cameras and the separate receipts for each game in a single archive. Sharing byte-identical files reduced the three compressed pairs from 532.5 MB to 229.4 MB. I checked every file against the two originals before publishing and verified each public download. [Blarglike](https://github.com/lucronn/sdcp/releases/download/queued-racing-refill/ubuntu-pair-blarglike.tar.gz) · [Cavebots](https://github.com/lucronn/sdcp/releases/download/queued-racing-refill/ubuntu-pair-cavebots.tar.gz) · [Asteroid Capitalist](https://github.com/lucronn/sdcp/releases/download/queued-racing-refill/ubuntu-pair-asteroid_capitalist.tar.gz) · [Sizes and checksums](starter-archives.json)
