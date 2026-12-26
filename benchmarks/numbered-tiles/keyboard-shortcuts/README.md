# Finding a shorter finish mid-puzzle

At 2.6 seconds, both players had made six moves on the same sliding puzzle. The trial checked its route again and found a 74-move finish where it had been planning 112. At 3 seconds the selected player pressed Right and the trial pressed Up, on exactly the same picture. The trial finished in **32.4 seconds and 80 moves**. The selected player took **47.6 seconds and 118 moves**. [Watch the two arrows and both finishes](../../../media/practice-demos/fifteen-keyboard-route/shorter-finish.mp4)

| Host | Shuffle and arrow convention | Confirmed swaps, selected → trial | Time to solved board | Decisions, selected / trial |
| --- | --- | ---: | ---: | ---: |
| Mac | 274913 · tile | 118 → 80 | 47.6 → 32.4 s | 449 / 449 |
| Mac | 631784 · gap | 99 → 97 | 40.0 → 39.2 s | 449 / 449 |
| Mac | 856219 · tile | 101 → 73 | 40.8 → 29.6 s | 449 / 449 |
| Ubuntu | 631784 · gap | 99 → 97 | 40.0 → 39.2 s | 448 / 448 |
| Ubuntu | 856219 · tile | 101 → 73 | 40.6 → 29.4 s | 449 / 449 |

The first row used the development board. The other two shuffles were frozen before either player opened them. In the table, *tile* means the arrow moves the numbered tile. *Gap* means it moves the empty square. Each pair received the same opening picture and instructions. A separate labeled image reader checked every counted swap and matched it to an accepted arrow. All ten games ended on solved boards. [Registration](registration.md) · [Mac measurements](mac.json) · [Ubuntu measurements](ubuntu.json)

On the held-out boards, the Mac trial used 170 swaps against 200 and took 68.8 seconds against 80.8 (14.9% less time). The Ubuntu trial used 170 swaps against 200 and took 68.6 seconds against 80.6 (14.9% less time). Both Ubuntu notebooks sent an opening arrow on frame 4 of shuffle 631784 and next received a decision on frame 12. Their replies took 157 and 161 ms. They each received 448 of 449 turns. The four pictures for frames 5–8 arrived as history in the next request, so all 1,796 original frames are recoverable for each player. The original native workflow is marked failed for that pair. The candidate remains experimental under the registered complete-clock rule. [Qualification](qualification.json) · [Original native run](https://github.com/lucronn/sdcp/actions/runs/51965495451)

The trial reuses the selected keyboard search. After a confirmed 4×4 slide it can examine up to 1,200 positions in the queue and replace the remaining route only if a shorter complete finish exists. It still issues one arrow at a time. The reconstructed trial reproduced all 2,244 recorded decisions across the five practice games. The older route and trial also agreed on all 1,094 decisions on a small keyboard board, a long 4×4 click game and four Kaggle starters. Both native packages and the Mac package reproduced the same trial after 934 installed tests. [Trial change](planner.patch) · [Every route revision](routes.json) · [Other games](controls.json) · [Notebook and source](https://github.com/lucronn/sdcp/releases/tag/fifteen-keyboard-route)

I replayed the delayed Linux opening five times on a Mac, each in a fresh process. The median time inside the selected picture reader and planner was 92.8 ms of CPU. Recognizing the repeated grid took 16.2 ms, reading its numbers took 35.5 ms and finding the opening route took 39.8 ms. The route time includes 17.4 ms building the walking-distance table. In five more fresh processes I built that table before the first picture. Preparation took 17.8 ms at the median. Time charged to the first picture fell to 73.5 ms, and the opening arrow matched every time. [Prepared opening measurements](prepared-opening.json)

These local CPU times measure the puzzle code. The live Linux figures above include the full return trip. [Five original measurements](opening-profile.json) · [Reproduce the cold opening](opening.py)

## Reproduce a game

Use Python 3.12 and the [organizer dependencies](../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt). From this directory run either command in a new output directory. The reader downloads the source and camera archive by digest, checks the JPEGs including late history, and recomputes the game's scores and move records. The Ubuntu gap command reproduces the recorded missed update. [All release digests](archives.json)

```sh
python recount.py mac development ./cache ./mac-check
python recount.py ubuntu gap ./cache ./ubuntu-gap-check
```

Download and unpack the trial's `practice-source.tar.gz` for `TRIAL_SOURCE`. The first command above restores both original game folders. Replay the trial's exact decisions and changes of route with the following command. The compatibility reader also accepts the [archived 3×3 camera](../rectangular-boards/), [4×4 click game](../line-clicks/) and [starter circuit](../../mixed-practice-roster/complete-camera/). [Progress issue](https://github.com/lucronn/sdcp/issues/272)

```sh
python trace.py ./mac-check/games/development-trial/game TRIAL_SOURCE ./mac-check/selected/kit ./route.json
```

From the unpacked trial source directory, run `python build_submission.py ../rebuilt.ipynb` to reproduce the experimental notebook. Its SHA-256 is recorded in the [package receipt](package.json).
