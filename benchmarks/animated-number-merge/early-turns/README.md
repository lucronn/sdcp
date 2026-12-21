# Choosing an arrow while 2048 is still moving

At **35.0 seconds** in the first recording, the tiles were still sliding up. There were six places a new 2 or 4 could land. The planner chose Right on all twelve possible boards. At **35.2 seconds**, the live player saw the settled grid and pressed Right. [Watch the 13-second replay](two-tenths.mp4)

| Saved six-minute game | Turns replayed exactly | Arrows calculable 200 ms earlier | Matched the following live arrow |
| --- | ---: | ---: | ---: |
| First board | 1,799 | 26 | 26 |
| Second board | 1,799 | 28 | 28 |

The trial checked that the game had acknowledged the preceding arrow. On the next picture it looked for the moving tile’s color at four points across the gap into an empty square. It required the board’s corners to stay in place. It checked every possible new tile and waited whenever the answers differed. During this replay I recorded its choice and sent the original control. That kept all 3,598 inputs identical to the real games. [First game decisions](shadow-first.json) · [Second game decisions](shadow-second.json) · [Replay instrumentation](trace.py) · [Frozen change](early.patch)

I registered a fresh six-minute comparison before playing a third board. The new notebook passed 416 source tests and the grid-recovery player passed 412. The live trial checks what happens when the earlier arrow is actually sent. [Registered score and delivery criteria](https://github.com/lucronn/sdcp/issues/70#issuecomment-7902574172) · [Notebook fingerprint](https://github.com/lucronn/sdcp/issues/70#issuecomment-7902645970)

To reproduce the saved-game result, prepare the [organizer kit and original game archives](../README.md), including the [second repaired game](../second-board/README.md). From this directory run the following commands with the benchmark’s Python environment.

```sh
python frozen.py /tmp/early-player
PYTHONPATH=/tmp/early-player python -m unittest discover -s . -p 'test_early_merge.py'
python trace.py /tmp/first-recovery /tmp/merge-kit /tmp/early-player ../recovery --shadow > /tmp/shadow-first.json
python trace.py /tmp/second-recovery /tmp/merge-kit /tmp/early-player ../second-board/recovery --shadow > /tmp/shadow-second.json
diff -u shadow-first.json /tmp/shadow-first.json
diff -u shadow-second.json /tmp/shadow-second.json
python shadow_film.py /tmp/first-recovery /tmp/two-tenths.mp4
```
