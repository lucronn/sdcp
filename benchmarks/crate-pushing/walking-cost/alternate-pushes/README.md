# Fewer steps to park four crates

Walking around a crate costs just as much as pushing it. I changed the warehouse player to count both. On four fresh puzzles it used **144 arrow presses**, down from **156**. On the clearest board it took two crates along different paths, made the same 17 pushes and cut the walk from 33 steps to 25. It won in **8.8 seconds**, down from **10.4**. [Watch the 14-second comparison](https://lucronn.github.io/sdcp/#replay-3830162e9dfb0e67) · [Trace each of the four crates](crate-paths.json)

On Mac, both players won all four. The new route finished earlier on two boards and tied on two. Total game time fell from **33.0 to 30.6 seconds**. Ubuntu reproduced the move totals. After a repeat, two Ubuntu games still missed the second decision slot, one per player. The new notebook stays experimental. [Mac scorecards](mac.json) · [Ubuntu scorecards](ubuntu.json) · [First Ubuntu attempt](ubuntu-first.json) · [Experimental download](https://github.com/lucronn/sdcp/releases/tag/warehouse-footsteps)

| Warehouse | Keypresses, previous → candidate | Mac win, seconds | Ubuntu win, seconds | Ubuntu missing frames, previous / candidate |
| --- | ---: | ---: | ---: | --- |
| 37 | 45 → 41 | 9.2 → 8.4 | 9.2 → 8.4 | none / none |
| 58 | 50 → 42 | 10.4 → 8.8 | 10.4 → 8.8 | none / none |
| 79 | 30 → 30 | 7.0 → 7.0 | 7.2 → 7.0 | 8 / none |
| 100 | 31 → 31 | 6.4 → 6.4 | 6.4 → 6.6 | none / 8 |
| mirrored | 28 → 27 | 5.8 → 5.6 | 5.8 → 5.6 | none / none |

Each game allowed 30 simulated seconds. I froze both notebooks before opening these boards and alternated which player started. Every recorded win required a legal final push, an organizer receipt and a second picture of the victory screen. The fifth pair repeated the previously released mirrored-key task. Its scores are separate from the four new boards. The game organizer supplied no numerical score for these custom warehouses. [Registered comparison](registration.md) · [Input-sequence comparison across hosts](cross-host.json) · [Original release archives and checksums](archives.json)

## What changed

The old solver found a sequence of pushes, then tried reordering the same crate paths. The experimental solver also tries different paths. It counts the shortest legal walk to each push and can rejoin a known winning route from a different position. The normal reply explores at most 320 extra states on eligible boards. It keeps the original route unless it finds a complete finish requiring fewer keys. The participant sees only the organizer's pictures, controls, and action receipts. [Participant change](planner.patch) · [Regression tests](test_warehouse_footsteps.py)

On ten archived starting pictures, the number of verified keypresses fell from **372 to 328**. On one board the revised solver voluntarily made two extra pushes and saved eighteen walks. Median planning CPU on the Mac rose from **1.6 to 6.1 ms**. I measured nine alternating plans per picture, then took the median of the ten board medians. Per-game organizer request-to-reply timings appear in each host scorecard under `active_reply_ms`. [Opening pictures and timed routes](openings.json) · [Run the planning comparison](openings.py)

Across the final ten Ubuntu games, the previous player on board 79 and the candidate on board 100 each received 148 of the intended 149 decisions. The original camera history retained all 596 frames in each. On board 100 the missed turn put the candidate's win 0.2 seconds later despite identical keypress counts. The first Ubuntu attempt also missed frame 8 in the candidate run of board 79. Both original and repeated runs are available. [First native job](https://github.com/lucronn/sdcp/actions/runs/51886841100) · [Registered paired repeat](https://github.com/lucronn/sdcp/actions/runs/51887236604)

I changed one notebook cell. The installed source passed 890 tests. The development checkout passed 869 tests and rebuilt the identical warehouse cell, including the previously released move that reveals a target beneath the starting player. Its ordinary practice command reproduced all 149 decisions and pictures from the filmed board's Mac run, including the 8.8-second win. [Build receipt](builds.json) · [Working checkout](working-build.json) · [Practice command result](working-game.json)

## Reproduce the measurements

### Timing the first decision

I replayed the two Ubuntu openings that still missed a decision, using fresh Python processes on the Mac. Each pair ran nine times in alternating order. In one process I initialized the game rules with an empty brief before reading the camera. The experimental player's first decision fell from **52.2 to 8.3 ms** of thread CPU. Preparing the rules took **43.2 ms** before the turn. The previous player fell from **46.9 to 3.2 ms** with **42.8 ms** of preparation. Every replay gave the same reply as the corresponding live game. These runs measure where setup time is spent. The live Linux deadline still needs its own test. [Individual CPU readings](opening-cpu.json) · [Replay both first decisions](opening_cpu.py)

### Rebuild the scorecards

With Python 3.12, NumPy, Pillow and Polars installed, download the assets and run the checker in this directory. It checks the file sizes and SHA-256 digests before reconstructing the three scorecards from the original cameras and organizer records.

```sh
gh release download warehouse-footsteps -R lucronn/sdcp --dir /tmp/warehouse-footsteps
python verify.py /tmp/warehouse-footsteps
```

To repeat live play, give `play.py OUTPUT all --local SDK PREVIOUS CANDIDATE` the pinned public organizer kit and extracted packages. Each package contains the released notebook and its source in `installed/` or `source/`. The native workflow installs the six compiled helpers and runs the same games. [Play the two notebooks](play.py) · [Build the candidate](build.py) · [Render the comparison](film.py) · [Issue 243](https://github.com/lucronn/sdcp/issues/243)
