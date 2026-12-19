# Returning the ball in two unfamiliar games

The installed contest player missed a ball in Breakout at 20.60 seconds. SDCP moved the paddle under that same ball and sent it back up. In Pong it moved a vertical paddle to return a ball at 4.75 seconds. Both players saw the same four opening pictures on each court. [Watch the eight-second comparison](replay.mp4) · [Inspect the contacts](contacts.png)

| First 30 seconds | Installed player | First paddle controller | Shorter key holds |
| --- | ---: | ---: | ---: |
| Breakout returns visible at the paddle | 0 | 1 | 1 |
| Time to see 14 bricks removed | 29.20 s | 26.45 s | 26.45 s |
| First board cleared | Still one brick at 30 s | 26.80 s | 26.80 s |
| Pong returns visible at the right paddle | 0 | 1 | 1 |
| Pong balls seen beyond the right paddle | 7 | 1 | 1 |
| Commands replaced before finishing, Breakout / Pong | 0 / 0 | 13 / 10 | 0 / 0 |

The first Breakout picture already showed one point and two lives. At 20.65 seconds the installed player lost a life. Both paddle controllers kept the ball. At 26.75 seconds it touched the last brick with two lives still showing. The next picture showed zero points, three lives and a fresh board. The life counts were readable on all 596 delivered pictures in each game. [See the last brick and the next board](lives.png) · [Check every board reset](boards.json)

Each notebook received all 149 decisions on each court. The installed player tried its general movement sequence. The new controller follows a moving ball between two pictures, projects its path to the paddle, and measures how far the paddle moves when it presses a key. The first version could hold a key for four frames, as long as the entire decision interval. Capping the hold at three frames gave the release time to reach the game. [Original replies and JPEGs](games/) · [Controller](paddle.py) · [Three-frame change](short-pulses.patch)

These are two external browser games run through the organizer’s local gateway. The fixtures use the original HTML. The participant receives the description, directional controls, held inputs, timestamps and screenshot strip. The game names are withheld. A separate picture reader checks for an incoming and outgoing ball at the paddle, including across a one-frame pause at contact. It records visible passes and bricks separately. The last partial flight in a timed game can end outside its field of view. [Test registered before play](https://github.com/lucronn/sdcp/issues/41) · [Game versions and settings](protocol.json) · [Kit verification and empty preflight](fixture-receipts.json) · [Every measured return](external.json)

### Two full minutes

SDCP returned eight Breakout balls, cleared a board and finished with all three lives on the next board. The installed player returned one ball. Twice it lost its last life with one brick left. Both players began with the same board and two lives. [Watch both two-minute games side by side](two-minutes.mp4) · [Check the four runs and event times](extended.json)

| Visible event over 120 seconds | Installed player | Shorter key holds |
| --- | ---: | ---: |
| Breakout paddle returns | 1 | 8 |
| Breakout boards cleared | 0 | 1 |
| Breakout resets after losing the last life | 2 | 0 |
| Pong paddle returns | 0 | 1 |
| Pong balls past the player’s right paddle | 29 | 1 |
| Pong balls past the opponent’s left paddle | 0 | 27 |

The one Pong return at 4.75 seconds sent play toward the opponent. This game serves the next ball in the direction of the last miss, so a single return changed where the later serves went. All four runs answered 599 of 599 turns and each delivered 2,396 pictures. The playback uses the game clock and counts each event when the original pictures show it. [Plan registered before play](https://github.com/lucronn/sdcp/issues/41#issuecomment-7870334229) · [Original pictures and organizer receipts](longer/) · [Replay renderer](long_replay.py)

Tracking the ball took extra time. The median round trip from the Mac gateway to the player and back went from 2.3 to 9.3 milliseconds in Breakout and from 4.7 to 15.3 milliseconds in Pong. On both courts 95 percent of the new player’s replies arrived within 21 milliseconds. The game asks for a move every 200 milliseconds of game time. [Measured reply times](extended.json)

### The four public contest games

I also ran the organizer’s four public practice games for 30 seconds each on a Mac and a Linux VM. On the Mac, all 596 pictures and all 596 moves matched across the three notebooks. On Linux the gateway sometimes delivered different turns. The shorter-hold player matched the installed player on racing points, maze points and Cavebots buildings, and collected $30 more in space. [Six original circuits](circuits/) · [Scores, missed turns and picture comparisons](circuits.json)

| Host and player | Racing points | Maze points | Cavebots buildings paid for | Space dollars collected | Turns delivered out of 596 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mac, installed | 169 | 20 | 2 | $540 | 596 |
| Mac, first trial | 169 | 20 | 2 | $540 | 596 |
| Mac, shorter holds | 169 | 20 | 2 | $540 | 596 |
| Linux, installed | 169 | 20 | 2 | $510 | 591 |
| Linux, first trial | 169 | 20 | 1 | $550 | 594 |
| Linux, shorter holds | 169 | 20 | 2 | $540 | 592 |

For Cavebots, I replayed the first 18 delivered turns from each Linux run through both the installed and the shorter-hold notebook. Given the same pictures and previous input receipts, both reproduced the original move on all 54 turns. The replay reconstructs the held pointer from each confirmed click or move. The final Cavebots picture showed a battle in all six games. These are local practice measurements. [Three openings](linux-openings/) · [Replayed decisions](cave-prefixes.json) · [Which controller handled each game](routes.json)

### Selected on Mac and Linux

The shorter-hold notebook is now the default on both hosts. Each passed 350 project tests. I launched a fresh six-second maze game through each host’s active notebook link. Both served the verified build, made their first arrow move on frame 64, answered all 29 turns and scored one point. The Mac’s editable project and the Linux test checkout each rebuilt the selected notebook byte for byte. The Linux machine has a separately edited working copy. Its source files were preserved when I updated its active notebook link. [Selection criteria](qualification.json) · [Installed versions](registries.json) · [Fresh games from both defaults](selection.json)

### Reproduce the readings

Install Python, Pillow, NumPy and Polars. Run these commands from this directory. Rebuilding the video also requires FFmpeg.

```sh
python test_uncertain.py
python check_external.py > measured.json
diff -u external.json measured.json
python boards.py
python extended.py
python check_circuits.py
python qualification.py
python selected.py
python render.py
python long_replay.py
```

To replay the participant, use the registered parent notebook whose digest appears in `identity.json`, the contest practice project, and the organizer’s public kit. The first build uses the original paddle reader. For the shorter holds, copy `paddle.py` into a separate directory, apply `short-pulses.patch` there with `patch -p1`, and supply the resulting file to `build.py --module`. Compare the emitted digests with the appropriate identity before playing. [First notebook](identity.json) · [Shorter-hold notebook](short-identity.json)

```sh
python prepare.py /path/to/official /tmp/paddle-kit
python build.py /path/to/selected.ipynb /tmp/paddle-first.ipynb
python build.py /path/to/selected.ipynb /tmp/paddle-short.ipynb --module /path/to/patched/paddle.py
python play.py /path/to/practice-project /tmp/paddle-kit /tmp/paddle-short.ipynb /tmp/paddle-game court_b
```

Replaying the saved strips, held keys and previous replies through the served notebooks reproduced all 894 recorded decisions. Reflecting the decoded pictures put the bottom paddle at the top and the right paddle on the left. The two paddle controllers made the same 596 decisions on these reflections. This checks how the image coordinates are handled. The six played games above provide the outcome measurements. [Replay counts](actions.json) · [Decision replay](replay_actions.py)

To run the contestant project’s tests, change into the project directory and run `PYTHONPATH=/path/to/official python -m unittest discover -s tests`. The organizer kit supplies the `gga` package. [Prepare the tested source](stage_project.py) · [Mac and Linux test logs](suites/)
