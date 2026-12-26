# Two unseen sliding puzzles on Linux

On board 368159, both players used **54 slides in 21.8 seconds**. On board 847321, the new player used **51 slides in 20.6 seconds**, down from **63 slides in 25.4 seconds**. [Watch both first attempts](https://lucronn.github.io/sdcp/#replay-3a31025af6f09c00) · [Original scorecards](scores.json)

The Linux control reproduced the earlier **63 versus 43 slides**, finishing in 25.4 and 17.4 seconds. The frozen candidate passed the Linux game checks. A subsequent [Kaggle save](../../../../submission-output/kaggle-save/packed-native/) qualified a smaller package with the same player. [Registered thresholds](registration.md) · [Qualification result](qualification.json) · [Verified notebook download](selection.json)

| Four-by-four board | Player | Camera-confirmed slides | Pictured finish | Decisions | Longest reply |
| --- | --- | ---: | ---: | ---: | ---: |
| Known · 982643 | Previous | 63 | 25.4 s | 449 | 84.9 ms |
| Known · 982643 | Candidate | 43 | 17.4 s | 449 | 83.0 ms |
| First unseen · 368159 | Previous | 54 | 21.8 s | 449 | 72.4 ms |
| First unseen · 368159 | Candidate | 54 | 21.8 s | 449 | 75.8 ms |
| Second unseen · 847321 | Previous | 63 | 25.4 s | 449 | 122.3 ms |
| Second unseen · 847321 | Candidate | 51 | 20.6 s | 449 | 122.5 ms |

Each participant had its own 90-second organizer process. Both saw the same opening on each board. The independent scorer checked every adjacent slide against its accepted arrow, accounted for all 1,796 camera frames and confirmed all 448 observed input receipts per player. Each solved board stayed solved. The original cameras and commands are available for all six games. [Original downloads and hashes](archives.json) · [Native Ubuntu jobs](https://github.com/lucronn/sdcp/actions/runs/51993101945)

## What the planner did

The candidate learns what an arrow means from the first pictured slide. Its optional native search then tries to shorten the fallback route within a fixed budget of 250,000 expansions. On 368159 it checked a 53-move plan and kept it. On 847321 it checked an 84-move plan and replaced it with 50 moves. Replaying the original inputs reproduced all **1,347 candidate decisions**. On all three runs, the replay process mapped the x86-64 shared library built from the frozen source. [Replayed route choices](traces.json) · [Linux library identities](runtimes.json)

The package passed 941 tests on each Linux worker. On Mac and Ubuntu, the four original starter games each matched the previous notebook on all 149 pictures and controls per game. Ubuntu also executed the flat and nested Kaggle notebook save layouts. [Package checks](packages.json) · [Starter games and save layouts](stock.json)

## Reproduce

Use Python 3.12 and [the organizer requirements](../../../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt). From this directory, run `python recount.py fresh-a /tmp/fifteen-linux-a` to download and independently score the exact first attempt. Replace the case with `known` or `fresh-b` and use a new work directory. `python qualification.py .` recomputes the release decision. On x86-64 Ubuntu with a C++17 compiler and Playwright Chromium, `python run.py fresh-a /tmp/fifteen-new-game` plays a new pair and replays its decisions. [Frozen source, notebook and game archives](https://github.com/lucronn/sdcp/releases/tag/fifteen-native-route-linux) · [Tracked issue](https://github.com/lucronn/sdcp/issues/282)
