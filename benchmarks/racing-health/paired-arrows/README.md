# Turning a corner in Off Line

I tested three ways to move 12 pixels right and 12 pixels up in the public Kaggle practice game. The gateway reported both arrow keys held in all 46 simultaneous attempts. I could follow the car in 25 of them. It moved 12 pixels along just one axis each time. Reversing the list of arrows changed which axis won. [Watch the comparison](turning-a-corner.mp4) · [Every attempted move](attempts.json)

| What I sent | Readable attempts in the two 90-second games | What the pictures showed |
| --- | ---: | --- |
| One arrow for two frames | 35 | 12 pixels in the requested direction |
| Two arrows together for two frames | 25 | 16 moved vertically with the vertical key listed last. Nine moved horizontally with the horizontal key last. |
| Two frames on each axis in one reply | 20 | All reached the two-axis target in 400 ms. |
| The same two steps in separate replies | 39 | All reached the two-axis target in 500 ms. |

Time starts at the observation where the player sent its first reply. The organizer supplied a picture every 50 ms and requested a decision every 200 ms. I measured the first picture at the final position and checked the pictures that followed. The one-reply sequence saved two picture intervals. This measures time to visible movement in this game. A higher race score would require a separate test.

## Where the comparison repeated

The counts are readable attempts for **one reply / two replies** in the two 90-second games. A timing comparison qualified when each method had at least two readable attempts, all reached the endpoint measured from the single-arrow controls, and one median was faster. Both up-and-left and down-and-right had too few one-reply observations when the horizontal key came first. All eight combinations are in the [measurements](summary.json).

| Corner | Horizontal step first, readable | Median gain | Vertical step first, readable | Median gain |
| --- | ---: | ---: | ---: | ---: |
| Right and up | 3 / 2 | 100 ms | 2 / 6 | 100 ms |
| Left and down | 2 / 5 | 100 ms | 3 / 6 | 100 ms |
| Left and up | 0 / 4 | Insufficient | 4 / 6 | 100 ms |
| Right and down | 1 / 5 | Insufficient | 5 / 5 | 100 ms |

My first two 20-second games each sent 24 pulses. The car crashed before the first paired attempt. In each game only three single-arrow pulses could be measured. I kept those runs and registered a second pair that pressed Space again when the menu appeared. Of 184 attempts in the two longer games, 119 were readable. The other 65 include interrupted moves, obscured cars and the end of the recordings. The [attempt log](attempts.json) retains all 232 pulses across the four instruments, their receipts and the keys reported held at the next decision. [Original plan](registration.md) · [Revised plan](restart-plan.md) · [Dated registrations](https://github.com/lucronn/sdcp/issues/77)

I kept the five-choice racing planner. Its older comment recorded vertical-only movement when both keys were held. These tests show that the **order of the keys** mattered in the readable attempts. No simultaneous pulse met the registered condition for a diagonal-planner score trial. The Mac contestant remains the [warehouse-goals notebook](https://github.com/lucronn/sdcp/releases/tag/warehouse-goals-player).

## Reproduce the measurements

I also ran the selected notebook in an ordinary one-minute race. It answered all 299 requests. Ten of its 68 steering commands already contained separate horizontal and vertical steps in a single reply. Its final screen showed **349**. The practice gateway wrote 0.0 in its score row. This was a single-player observation of which controls it used. [Ten commands with frame numbers](installed-race/controls.json) · [Final game picture](installed-race/finish.jpg) · [Original one-minute race](installed-race/game.tar.gz)

The July 23 practice configuration used seed 3987577535. The archives contain the original organizer pictures and their timestamps, the responses, game receipts and score row. Each directory includes the archive's SHA-256. [First order, 20 seconds](direct) · [Reversed, 20 seconds](reverse) · [First order with restarts, 90 seconds](timed-direct) · [Reversed with restarts, 90 seconds](timed-reverse)

The independent reader locates the car on the 256-pixel playfield. It requires a stable start and finish, a visible car throughout the motion and movement within two pixels per axis of the target for a match. It excludes windows containing a menu and records the reason. The test notebooks answered all 1,096 requests in these four games. [Position reader](motion.py) · [Receipt and position checks](measure.py) · [Frozen notebook identities](identity.json)

From this directory, use Python 3.12 or later, NumPy and Pillow. Run `python measure.py --check` to recalculate the four measurement games from the archives and `python installed.py --check` to verify the ordinary race. To regenerate the replay, unpack each 90-second archive in a directory named after its run, install FFmpeg and run `python replay.py PARENT turning-a-corner.mp4`.
