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

### Reproduce the readings

Install Python, Pillow, NumPy and Polars. Run these commands from this directory. Rebuilding the video also requires FFmpeg.

```sh
python test_uncertain.py
python check_external.py > measured.json
diff -u external.json measured.json
python boards.py
python extended.py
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
