# Two turns on the April maze

On the April 17 practice maze, the installed player's best score was **352**. A trial that put more value on saving charge peaked at **224**. Each ran alone on the same Mac for ten minutes and answered all 2,999 organizer requests. I kept the installed notebook. I read the scores from the on-screen Blarglike counter. [Watch the 16-second comparison](two-maze-turns.mp4) · [Scores, controls and checks](2026-04-17.json) · [Registered comparison](https://github.com/lucronn/sdcp/issues/33#issuecomment-7899512082)

| Player | Highest floor at its peak | Food at its peak | Points | Replies |
| --- | ---: | ---: | ---: | ---: |
| [Installed](2026-04-17-installed.tar.xz) | 16 | 22 | 352 | 2,999 |
| [Trial](2026-04-17-detour.tar.xz) | 14 | 16 | 224 | 2,999 |

## The first different move

After 606 identical pictures and replies, both players had 29 charge on floor two. The installed player went left. Its model gave that move a 67% catch estimate over five moves. The eventual route to the exit, counting only stationary batteries, left 25 charge. Going down gave a 64% estimate and left 27 charge. The trial went down. The catch estimates discount later catches. They describe what the player expected on that picture. [Original game picture](first-choice.jpg) · [Recompute the four options](price.py)

The next arrows reversed the order. One player went left then down, the other down then left. **0.8 seconds later the two game pictures were byte-for-byte identical again.** Both entered floor three at 2:05 with 31 charge and four food. The first difference in food came at 2:08.6 on floor three. The installed player had five food and 33 charge. The trial had four food and 22 charge. The full comparison includes every subsequent retry. [First differing actions, floor crossings and attempt peaks](2026-04-17.json)

The trial used the existing five-move forecast only in a previously seen room whose known exit budget was out of reach. When two ordinary steps could still catch a flower, it compared the stationary charge saved with the expected extra charge from the chase. A nearby flower, a battery landing or a move onto the stairs kept its ordinary handling. [Notebook patch](detour.patch) · [Focused cases](flower_detour_cases.py)

## A wall that briefly looked like open floor

On entry to floor nine, a yellow mark covered one square. The player read it as open floor. Within 0.8 seconds the mark had cleared and two readings from different player positions showed the wall. [On entry](wall-3824.jpg) · [First clear reading](wall-3836.jpg) · [Second clear reading](wall-3840.jpg) · [Earlier visit](wall-1396.jpg)

A separate trial waited for the entire wall layout to match a single earlier entrance from two player positions. It then raised the remembered exit requirement to 23 charge on three retries. Replaying the frozen notebook against all **2,999 archived turns** produced the installed player's exact controls. The replay used original JPEGs for 60 turns and recorded screen readings for the others. I kept this change out of the installed player. [Three confirmations and replay digest](wall-replay.json) · [Patch](wall.patch) · [Registered wall test](https://github.com/lucronn/sdcp/issues/33#issuecomment-7899468683)

## Earlier runs and reproduction

I also ran the three notebooks at the same time on the Mac. Each missed decisions, and the Mac entered low-power sleep during the group. The installed run delivered 2,880 turns and reached 583.9 game seconds. The wall trial delivered 2,924 and reached 589.85 seconds. The detour trial delivered 2,971 and reached 600 seconds. The table above uses the subsequent isolated games. [First installed run](2026-04-17-overlap-installed.tar.xz) · [First wall trial](2026-04-17-overlap-wall.tar.xz) · [First detour trial](2026-04-17-overlap-detour.tar.xz)

Both trial notebooks rebuilt identically on Mac and Debian ARM64. The wall version passed 414 source tests on each. The detour version passed 412 on each. The April score gate ended qualification before the June board. [Notebook identities](identity.json) · [Source test results](source-tests.json) · [Installed notebook](../../flight-shield-centers/window-reads/candidate.ipynb)

With Python, Pillow, NumPy and Polars installed, run these commands here to rebuild the frozen notebook and check the scores, action receipts, image hashes and six targeted cases. The video renderer uses FFmpeg.

```sh
python verify.py --check
python verify.py --build detour --output /tmp/maze-detour.ipynb
python movie.py /tmp/two-maze-turns.mp4
```

To repeat the recorded-input test, use the organizer kit containing `games.json` and `gga/`, a native compiler, and this checkout's input archives.

```sh
python replay.py /tmp/maze-detour.ipynb /path/to/organizer ../april-17-installed/retry-order/optical.py april /tmp/replayed.json
```
