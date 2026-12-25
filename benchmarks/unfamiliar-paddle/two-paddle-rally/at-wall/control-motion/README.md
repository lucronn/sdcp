# Which paddle did that key move?

The instructions said W and S moved the left paddle. S moved the **right** paddle down 18 pixels. W moved it back up 18 pixels. The left paddle stayed in the same position for both keys. At **2.40 seconds**, the revised player switched its assignments. It returned **eight balls in a row** and missed once. The released wall reader returned zero and missed fifteen in the same minute. Both answered all 299 decisions. [Every move and the original picture identifiers](steady/mac-exchanged.json)

![The two original paddle crops before and after S and W were acknowledged](two-keypresses.png)

## How the player measures a key

A grid picture arrives before the game draws the effect of its acknowledged input. The player saves the pictured centers of both paddles when the organizer confirms a single requested key. On the following complete camera interval, it checks which paddle traveled in the requested direction while the other stayed still. The player requires two different keys to contradict the brief before exchanging the two advertised pairs. It learns from the moves it was already making to return the ball. It never gets the game's internal control map. [Initial implementation](motion.patch) · [Handling an unchanged view](steady/steady.patch)

The first version discovered the right paddle had moved on frame 16, then erased that observation during the pause after a miss. Frames 28 and 32 contained eight valid camera pictures identical to the last one inspected. The revision keeps completed evidence through exactly matching, uninterrupted pictures. A missing frame, an unverified image or a changed window clears it. The first version made the same zero returns and fifteen misses as the released player. [First run](mac-exchanged.json) · [Regression tests](steady/test_paddle_motion.py)

The contest camera supplies JPEGs at 20 Hz for this independent game. A separate scorer reads the paddle centers and ball reversals directly from those original pictures. For each correction it also checks the actual key request, the organizer's acknowledgement and all five pictures from acknowledgement to confirmation. The test court can switch physical controls midgame. The patch of color in its corner lets the scorer date the switch from the recording. The participant uses the paddles to decide. [Frozen criteria](registration.md) · [Additional unseen timing](steady/registration.md) · [Court fixture](match.py) · [Independent verification](audit_motion.py)

## When the controllers switch

The held-out court initially described both controls correctly. After 300 game updates following the first keypress, the court exchanged the physical keys. The observer dated that change from the color marker in the original camera at **15.60 seconds**. The player changed its own assignments at **32.00 seconds**, after two different acknowledged keys moved the other side. The two actions and paddle positions for each correction are in the scorecards. [Watch the complete minute at twice game speed](../../../../../media/practice-demos/paddle-key-feedback/the-controllers-switched.mp4) · [Original fixture](match.py)

| Host and case | Returns, previous → revised | Misses, previous → revised | Returns in the last 30 s, previous → revised | Time of correction (s) |
| --- | ---: | ---: | ---: | ---: |
| [Mac, correct labels, first camera incomplete](steady/mac-correct.json) | 9 → 9 | 1 → 1 | 5 → 5 | — |
| [Mac, correct labels, complete repeat](steady/mac-correct-repeat.json) | 9 → 9 | 1 → 1 | 5 → 5 | — |
| [Mac, wrong labels from the start](steady/mac-exchanged.json) | 0 → 8 | 15 → 1 | 0 → 5 | 2.40 |
| [Mac, midgame switch](steady/mac-handoff.json) | 2 → 6 | 12 → 5 | 0 → 4 | 32.00 |
| [Mac, later switch](steady/mac-late.json) | 4 → 8 | 8 → 2 | 0 → 4 | 32.60 |
| [Ubuntu, midgame switch](steady/ubuntu-handoff.json) | 2 → 6 | 12 → 5 | 0 → 4 | 32.00 |

The first run with correct labels is preserved above. The previous player received 298 of 299 requests and 1,192 of 1,196 pictures. Frame 8 was missing. The revised player received the complete minute. Both then replayed the same court separately with identical notebook files, seed, viewport and opening pictures. They matched 299 of 299 controls and 1,196 of 1,196 pictures in the fresh pair. [First correct-label camera](steady/mac-correct.json) · [Fresh correct-label pair](steady/mac-correct-repeat.json)

The later handoff used a different practice date and occurred after 460 updates. The first revision also completed the original handoff on both hosts and never corrected its mapping. [First Mac attempt](mac-handoff.json) · [First Ubuntu attempt](ubuntu-handoff.json) · [Held-out timing protocol](steady/registration.md)

Both machines reproduced all 596 previous controls and decision pictures on the regular four-game circuit. The Ubuntu worker ran both notebook input layouts. The notebook returned from a private Kaggle CPU save reproduced 897 actions when served the three original challenge cameras locally. A new late-handoff game repeated all 299 moves and 1,196 pictures. The private save produced a placeholder row. These are practice results. [Mac circuit](steady/stock-mac.json) · [Ubuntu circuit](steady/stock-ubuntu.json) · [Returned notebook](steady/kaggle-check.json) · [Repeat game](steady/repeat.json) · [Qualification](steady/qualification.json)

Three archived single-paddle cameras also reproduced all 447 previous actions. [Control counts](steady/single-paddle-controls.json) · [Private save receipt for the first revision](first-private-save.json)

I synced the selected GitHub download into a fresh local registry and checked the project’s normal practice entry. Playing the later controller swap through that entry reproduced all 299 controls and all 1,196 camera pictures. [Download and game receipt](normal-entry.json) · [Raw game](https://github.com/lucronn/sdcp/releases/download/paddle-key-feedback/normal-entry-mac.tar.gz)

## Reproduce

Install the organizer practice environment, including the pinned SDK and its browser. Download the previous paddle-at-the-wall source for `PARENT` and its selected notebook for `PREVIOUS`. The release includes both experimental source packages, their notebooks, the captured games and the full ordinary circuits. The development checkout contains the original game recordings used for the progress tracker. [Raw release assets](https://github.com/lucronn/sdcp/releases/tag/paddle-key-feedback) · [SHA-256 and size of every archive](archives.json)

```sh
python build.py PARENT/practice-source.tar.gz KIT /tmp/paddle-build steady
python match.py /tmp/game-recordings KIT /tmp/paddle-build/installed PREVIOUS/sdcp-contest.ipynb /tmp/paddle-build/sdcp-contest.ipynb --steady --cases correct exchanged handoff late
python audit_motion.py /tmp/game-recordings /tmp/paddle-build/installed KIT handoff.json --case handoff --steady
python film_motion.py /tmp/game-recordings handoff.json the-controllers-switched.mp4
```
