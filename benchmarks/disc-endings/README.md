# One square changed the winner

With 16 empty squares, the [earlier notebook](../disc-captures/README.md) chose H3 in a game it could still win. I moved part of its search budget to checking how the game actually ends. It picked B2 and turned a **28–36 loss into a 36–28 win** against the same opponent. [Watch both endings](../../media/practice-demos/disc-endings/turn.mp4)

## A decision I could check

Both players saw the same picture at 17.8 seconds and played black. Counting columns A to H from the left and rows 1 to 8 from the top, there were seven legal moves. With best play on both sides, H3 loses by eight. Only B2 wins, by two. The actual opponent gave up another six discs of margin. [All seven alternatives](decision.json) · [Independent analysis](../disc-captures/turning.json)

The earlier search ran out of work after finishing 14 moves ahead. The [revised planner](disc_search.c) first keeps the answer from 11 moves ahead. With 14 to 16 squares left it then tries to finish the game in one search. If that search stops early, the player still has a legal move. I changed only the native search source in the notebook. [Builder](build_endings.py)

The revised search proved B2 in **301,018 positions** under the same 450,000 limit. It solved all eight rotations and reflections of that board. With one position less than each proof required, it returned the completed 11-move choice every time. [Results](symmetry.json) · [Tests](test_endgame.py)

## Seven paired games

These are local runs in the organizer’s public SDK. Both players were black against the same two public opponents and the same seeds. The first five results for the earlier notebook come from the archived [previous recordings](../disc-captures/cameras.tar.xz). I added two new seeds before starting the comparison. [Frozen inputs](freeze.json) · [Scorecards](comparison.json) · [New cameras and receipts](cameras.tar.xz)

| Game | Earlier | Revised |
| --- | ---: | ---: |
| Full window | 53–11 | 53–11 |
| Original seed | 47–17 | 47–17 |
| Second published seed | 24–40 | 24–40 |
| Seed A | 54–10 | 54–10 |
| Seed B, the missed win | 28–36 | **36–28** |
| New seed C | 43–21 | 43–21 |
| New seed D | 41–23 | 42–22 |

Wins went from **5/7 to 6/7**. Five pairs followed identical moves. Both players won the two new games, with a combined margin of +40 for the earlier search and +42 for the revision. In the remaining loss the independent solver found that black was already losing with 18 squares left.

I started several games together. One run of seed B missed frame 200 after a 123.109 ms reply. I excluded it and repeated that seed with the same notebook, giving it a separate playing window. All 14 counted games have 299 decisions, 298 acknowledgments and 1,196 camera frames each. Every placement and flip reconciled and every reply arrived under 200 ms. [Incomplete attempt](attempt1.json) · [Comparison checks](matches.py) · [Replayed player](trial-replay.json)

## Qualification

The revised notebook passed 1,112 installed tests. The serialized upload used 1,018,821 bytes. The [first starter run](first-stock.json) missed a decision in the maze. I repeated all four starters separately and verified 596 matching actions and images. Kaggle completed a private CPU save with 36 matching cells and eight native helpers. I downloaded the notebook, compiled the helper sources locally and matched all 2,093 decisions and 217 placements on the seven recordings. [Test and build evidence](selection.json) · [Starter retry](stock-comparison.json) · [Kaggle return](hosted.json) · [Download replay](download.json) · [Issue 369](https://github.com/lucronn/sdcp/issues/369)

## Reproduce

Run the [earlier build and archive extraction](../disc-captures/README.md#reproduce) in its directory first. Run the following here with the same source and organizer kit. The new archive carries all 14 result cards and the nine new sets of cameras. Use the earlier archive to view the five retained games.

```sh
python -I -B build_endings.py ../disc-captures/trial/sdcp-contest.ipynb "$SOURCE" "$KIT" .. trial
tar -xf cameras.tar.xz
python -B matches.py compare freeze.json pairs checked.json --reader ../disc-captures
python -I -B ../disc-captures/replay.py trial "$KIT" .. freeze.json pairs trial/sdcp-contest.ipynb replayed.json
cc -std=c11 -O3 -fPIC -shared disc_search.c -o disc_search_v1.so
python -I -B test_endgame.py ../disc-captures/disc_search_v1.so disc_search_v1.so decision.json ../disc-captures/test_search.py
python -I -B verify_decision.py ../disc-captures/pairs/trial/holdout2 pairs/trial/holdout2 . ..
python -B film_end.py ../disc-captures/pairs/trial/holdout2 pairs/trial/holdout2 . ../.. turn.mp4
```

I rebuilt all three notebook versions, both comparison reports and the endgame video from fresh directories. The resulting notebook, report and video digests matched. Compiler and encoder versions can change binary hashes. [Reproduction record](reproduced.json)
