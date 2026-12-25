# Which paddle did that key move?

The instructions said W and S moved the left paddle. S moved the **right** paddle down 18 pixels. W moved it back up 18 pixels. The left paddle stayed in the same position for both keys. At **2.40 seconds**, the revised player switched its assignments. It returned **eight balls in a row** and missed once. The released wall reader returned zero and missed fifteen in the same minute. Both answered all 299 decisions. [Every move and the original picture identifiers](steady/mac-exchanged.json)

![The two original paddle crops before and after S and W were acknowledged](two-keypresses.png)

## How the player measures a key

A grid picture arrives before the game draws the effect of its acknowledged input. The player saves the pictured centers of both paddles when the organizer confirms a single requested key. On the following complete camera interval, it checks which paddle traveled in the requested direction while the other stayed still. The player requires two different keys to contradict the brief before exchanging the two advertised pairs. It learns from the moves it was already making to return the ball. It never gets the game's internal control map. [Initial implementation](motion.patch) · [Handling an unchanged view](steady/steady.patch)

The first version discovered the right paddle had moved on frame 16, then erased that observation during the pause after a miss. Frames 28 and 32 contained eight valid camera pictures identical to the last one inspected. The revision keeps completed evidence through exactly matching, uninterrupted pictures. A missing frame, an unverified image or a changed window clears it. The first version made the same zero returns and fifteen misses as the released player. [First run](mac-exchanged.json) · [Regression tests](steady/test_paddle_motion.py)

The contest camera supplies JPEGs at 20 Hz for this independent game. A separate scorer reads the paddle centers and ball reversals directly from those original pictures. For each correction it also checks the actual key request, the organizer's acknowledgement and all five pictures from acknowledgement to confirmation. The test court can switch physical controls midgame. The patch of color in its corner lets the scorer date the switch from the recording. The participant uses the paddles to decide. [Frozen criteria](registration.md) · [Additional unseen timing](steady/registration.md) · [Court fixture](match.py) · [Independent verification](audit_motion.py)
