# Making the second turn of Fifteen

Across four paired Linux games, the median time to return the first arrow fell from **171 ms to 96 ms**. I moved the digit templates and a table of puzzle distances to startup. The new player received the second turn in **4 of 4** games. The first-reply median fell **44.2%**. The puzzle baseline was the [previous shorter-route trial](../), which had not qualified for selection. Each participant ran in a fresh organizer process. Gap A and B repeat the original problem in opposite player order. The four pairs cover three distinct shuffles. [Frozen test plan](registration.md) · [Native jobs](https://github.com/lucronn/sdcp/actions/runs/51967978070)

The previous player missed the second turn in every Linux game. The new player received all 449 turns each time and solved each board 0.2 seconds sooner, using exactly the same moves. The four late pictures arrived on frame 12 in each previous-player run. On untouched shuffle 549173, the prepared player verified 61 moves and first saw the solved board at 24.6 game seconds. The registered checks passed. I selected this notebook for contest practice. [Qualification](qualification.json) · [Watch the Linux comparison](https://lucronn.github.io/sdcp/#milestone-making-the-second-turn-of-fifteen)

## First attempts

Each cell lists previous / prepared. The opening time includes the return trip to the organizer. The next frame is the next decision the player actually received. A picture arriving later in history cannot give the player its turn back.

| Host and case | Shuffle | First reply (ms) | Next frame | Turns | Verified swaps | Solved (s) | Pair checks |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Ubuntu · gap-a | 631784 | 157.7 / 87.8 | 12 / 8 | 448 / 449 | 97 / 97 | 39.2 / 39.0 | passed |
| Ubuntu · gap-b | 631784 | 185.2 / 103.6 | 12 / 8 | 448 / 449 | 97 / 97 | 39.2 / 39.0 | passed |
| Ubuntu · tile | 856219 | 221.8 / 116.3 | 12 / 8 | 448 / 449 | 73 / 73 | 29.6 / 29.4 | passed |
| Ubuntu · fresh | 549173 | 153.2 / 82.6 | 12 / 8 | 448 / 449 | 61 / 61 | 24.8 / 24.6 | passed |
| Mac · gap-a | 631784 | 96.9 / 45.5 | 8 / 8 | 449 / 449 | 97 / 97 | 39.2 / 39.2 | passed |

The scorer reads each tile from the original images, checks that adjacent tiles exchanged places, and matches the resulting move to an accepted arrow. It checks the separately recorded solved reference, recent and late picture hashes, and both installed notebook identities. The clocks span 90 game seconds, with 449 scheduled calls and 1,796 frames eligible to be sent. The last reply has no later receipt. [Ubuntu scorecards](ubuntu.json) · [Mac scorecard](mac.json) · [Recount code](run.py)

## Where the time goes

Five fresh Mac processes per option saw the same original Linux opening. I timed construction after module import, then the actual participant step. All 25 returned the recorded arrow. Values below are median CPU milliseconds. Wall times and individual samples are in the data. On Mac the new player spent about 45 ms more at startup and 44 ms less on the first decision. The live figures above also include dispatch and transport. [Measurements](timing.json) · [Timing program](timing.py)

| Variant | Before the game | First decision |
| --- | ---: | ---: |
| Previous player | 9.5 | 88.1 |
| Prepare distances | 26.5 | 72.9 |
| Prepare digits | 36.7 | 60.8 |
| Prepare both | 53.5 | 44.3 |
| Installed new player | 54.4 | 44.3 |

## The four standard games

On each host, all **596 pictures and actions** matched the previous contest download across the four public starter games. The two native Linux save layouts were checked against their real offline notebook output. The stock checks also compare score, complete clocks, and action receipts. These are practice results. [Mac circuit](mac-stock.json) · [Ubuntu circuit and save outputs](ubuntu-stock.json) · [Decision](qualification.json)

## Reproduce

Use Python 3.12 and the [organizer dependencies](../../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt). From this directory, download and rescore one original pair into a new directory. The output includes both per-move ledgers.

```sh
python reproduce.py ubuntu gap-a ./cache ./recount
python qualification.py .
```

The new source package installs 936 passing tests and builds six native helpers. Run the public workflow to rebuild both players and play again. The release includes the notebook, its source, all five original game pairs and both four-game circuits. [Release assets](https://github.com/lucronn/sdcp/releases/tag/fifteen-prepared-opening) · [Checksums](archives.json) · [Build receipt](package.json) · [Original issue](https://github.com/lucronn/sdcp/issues/272)
