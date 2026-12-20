# Timing a game from the ordinary practice command

Use `--profile-rendering` to see how long the browser spends advancing each game frame and waiting for its picture. Add `--profile-decisions` to measure how much of the player's callback ran during those frames. The two clocks can cover the same time. In the six-second Mac maze, callbacks ran for 225 ms, and all but 5 μs of that overlapped a frame. [Original four-game run](mac-four.tar.xz)

```sh
python practice_notebook.py SELECTED.ipynb NEW_DIRECTORY --official ORGANIZER_DIRECTORY \
  --games blarglike --minutes 0.1 --profile-rendering --profile-decisions
```

Open `practice.json` for the per-game totals. The individual timestamps are under `render-timings/GAME/attempt-N.jsonl.gz`. A second attempt writes its own file, including when the first attempt exited in the middle of a frame. The practice command leaves rendering clocks off by default. The stock organizer and submitted player continue to use their original code.

On Mac, a single maze with both clocks off and the same maze inside the four-game run both scored one point from the same opening picture. The four-game run includes 120 frames and 29 applied replies per game. A separate race exercised the rendering clock alone. A maze through the installed command exercised the memory-mapped decision clock, including its original binary timestamps. [Default maze](mac-default.tar.xz) · [Rendering-only race](mac-browser.tar.xz) · [Installed Mac maze](mac-installed-live.tar.xz)

The [patch](practice-notebook.patch) adds the option to the two existing practice runners. Place [practice_render_clock.py](practice_render_clock.py) alongside the patched runner. The [focused tests](test_practice_render_clock.py) exercise a failed picture and a retry with a test browser. The game archives above came from the actual organizer browser. Run `python check_cli.py` to check the game outputs, installation receipts, original frame intervals and callback overlap. [Verification code](check_cli.py)

On the VPS desktop guest, the installed command recorded 120 frames and 29 replies. The six seconds of maze took 17.93 seconds of frame time, including 13.86 seconds waiting for pictures. All 0.81 seconds of player decisions overlapped those frames. The pictured score was one. The full practice suites passed 361 tests on Mac and 301 on Linux. [VPS maze](linux-maze.tar.xz) · [Both installations](install/) · [Recalculated totals](verified.json)
