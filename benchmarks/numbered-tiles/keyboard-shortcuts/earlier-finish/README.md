# A shortcut on the second move

After one slide, SDCP knew which way the arrow keys moved the tiles. Its plan for the rest of the puzzle was 80 slides long. The trial found a 60-slide route before pressing the next key. The current player cut four slides out of its own plan at 13.4 seconds. That made the final tally **77 to 61**. [Watch the Mac race](https://lucronn.github.io/sdcp/#replay-7107731aff9ec0e7) · [Video and camera checksums](film.json)

I tested the same change on two new puzzles. **Both players took 117 slides in total on each host.** The [rule I wrote before play](https://github.com/lucronn/sdcp/blob/fd70cdc64b7dee70dea359bc36a10fc8cb6a3878/benchmarks/numbered-tiles/keyboard-shortcuts/earlier-finish/registration.md) required fewer slides on the new boards. I kept the trial experimental. [Decision](results.json) · [Selected notebook](release.json) · [Issue 342](https://github.com/lucronn/sdcp/issues/342)

## Eight races on five boards

Each row links to the original camera archive. The plan counts start after the first successful slide and show how many moves each player chose at that point. Final counts include that first slide and all later changes of plan. The clocks show the first verified solve in game seconds.

| Host and board | Arrow moves | Plan, current → trial | Slides, current → trial | Seconds, current → trial |
| --- | --- | ---: | ---: | ---: |
| [Ubuntu · 596243 · familiar](https://github.com/lucronn/sdcp/releases/download/fifteen-earlier-finish/ubuntu-prior-tile.tar.gz) | tile | 71 → 51 | 68 → 50 | 27.4 → 20.2 |
| [Ubuntu · 713986 · familiar](https://github.com/lucronn/sdcp/releases/download/fifteen-earlier-finish/ubuntu-prior-gap.tar.gz) | gap | 80 → 60 | 77 → 61 | 31.0 → 24.6 |
| [Ubuntu · 462817 · familiar](https://github.com/lucronn/sdcp/releases/download/fifteen-earlier-finish/ubuntu-prior-last.tar.gz) | tile | 56 → 56 | 55 → 55 | 22.2 → 22.2 |
| [Ubuntu · 592147 · new](https://github.com/lucronn/sdcp/releases/download/fifteen-earlier-finish/ubuntu-new-gap.tar.gz) | gap | 64 → 60 | 61 → 61 | 24.6 → 24.6 |
| [Ubuntu · 809361 · new](https://github.com/lucronn/sdcp/releases/download/fifteen-earlier-finish/ubuntu-new-tile.tar.gz) | tile | 55 → 55 | 56 → 56 | 23.0 → 23.0 |
| [Mac · 713986 · familiar](https://github.com/lucronn/sdcp/releases/download/fifteen-earlier-finish/mac-prior-gap.tar.gz) | gap | 80 → 60 | 77 → 61 | 31.2 → 24.8 |
| [Mac · 592147 · new](https://github.com/lucronn/sdcp/releases/download/fifteen-earlier-finish/mac-new-gap.tar.gz) | gap | 64 → 60 | 61 → 61 | 24.8 → 24.8 |
| [Mac · 809361 · new](https://github.com/lucronn/sdcp/releases/download/fifteen-earlier-finish/mac-new-tile.tar.gz) | tile | 55 → 55 | 56 → 56 | 23.2 → 23.2 |

The three familiar boards took **200 → 166 slides** and **80.6 → 67.0 seconds** on Ubuntu. Across the two new boards, both players finished in a combined **47.6 seconds** on Ubuntu and **48.0 seconds** on Mac. [Original scores](scores.json) · [Archive sizes and hashes](archives.json) · [Ubuntu jobs](https://github.com/lucronn/sdcp/actions/runs/52165014281)

### Why the new boards tied

On board 592147, the trial cut its remaining route from 64 to 60 at **0.6 seconds**. The current player found a four-slide saving at **8.6 seconds**, going from 44 to 40. Both finished in 61 slides. On board 809361, both chose a 55-slide finish after calibration and stuck to it. [Current player’s route checks](selected_traces.json) · [Trial’s route checks](traces.json)

## What changed

The current player looks for an exact solution for up to 250,000 positions. When that budget runs out with more than 12 slides left, the trial examines up to 20,000 more positions. It ranks them by five times the slides taken plus nine times a lower bound on the remaining slides. This favors positions that look closer to solved. I chose the weights using 64 local shuffles.

The player checks every swap through the solved board before accepting a shorter route. After four confirmed moves it can try the exact search again. [Planner changes](planner.patch) · [Tests](test_earlier_finish.py) · [Notebook hashes](builds.json)

## Evidence

Both players solved all eight of their games. A separate reader checked each move against the photographed tiles and a reference picture of the solved board. The organizer supplied 28,736 frames over 7,184 turns. All 7,168 observable follow-up receipts were clean. The slowest reply took 123.531 ms against the 200 ms limit. There were zero input timeouts.

I restored the archives and reproduced all 3,592 trial decisions. To explain the ties I also replayed the current player's 3,592 decisions. The route comparisons come from those replays. Finish and response times come from the original games. Another 32,791 recorded decisions matched the current player's controls across other tasks. [Replay counts](other_replays.json) · [Control records](controls/) · [Camera scoring](games.py)

## Reproduce the comparison

From this directory, use Python 3.12, a C++17 compiler and JPEG headers. The [Ubuntu workflow](../../../../.github/workflows/earlier-fifteen-finish.yml) shows the full setup. Each rebuild and recount needs a new output folder.

```sh
python -m pip install -r ../../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt
python assess.py --check
python other_replays.py controls | cmp - other_replays.json
python prepare_players.py /tmp/fifteen-players
python reproduce.py ubuntu new-gap /tmp/fifteen-players /tmp/fifteen-tie
python reproduce.py mac prior-gap /tmp/fifteen-players /tmp/fifteen-race
```

The first check recomputes the recorded decision, including the failed fresh-board condition. The next compares the saved control reports. Each recount downloads the named pair, checks its hash, reads the tiles and replays both players. Use any host and board listed in [the registration](registration.md). To cut the comparison from the Mac recount, install FFmpeg with libx264 and run `python film.py /tmp/fifteen-race prior-gap /tmp/fifteen.mp4`. The replay marks pauses and double speed, then shows the finish in real time. [Source, notebook and cameras](https://github.com/lucronn/sdcp/releases/tag/fifteen-earlier-finish)
