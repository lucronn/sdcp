# Back to the scoring stripe

The racer earns points on the green stripe. At 17.6 seconds both drivers had just collected the same blue refill. The old driver turned down. The trial steered back to the stripe **0.40 seconds sooner**. Its 30-second score went from **156 to 165**. [Watch the turn](after-the-refill.mp4#t=3)

Both drivers scored **176 and 166** on the two fresh courses and **169** on stock. [Compare all four scores](after-the-refill.mp4#t=16) · [Inspect the moves and pictures]()

In two-minute races, A went from **660 to 670**. Both drivers finished the fresh course at 86 after five game overs each. I released the new steering. [Longer races and stock checks](wider-results.json)

| Course | Released score | Trial score | Released seconds off stripe | Trial seconds off stripe |
| --- | ---: | ---: | ---: | ---: |
| A · diagnostic | 156 | 165 | 3.30 | 1.85 |
| C · fresh | 176 | 176 | 0.00 | 0.00 |
| D · fresh | 166 | 166 | 1.60 | 1.60 |
| Stock | 169 | 169 | 1.20 | 1.20 |

The released driver spent 6.10 seconds off the stripe across the four courses. The trial spent 4.65. The camera ran at 20 frames per second. The drivers could send a move every four frames. At 17.60 seconds on layout A the released driver steered right for one frame and down for three. The trial steered right for four. The center of the pictured car had 4 colored rows left when the release returned and 8 when the trial returned, measured in a 16-row sprite. [Per-race scorecards, first changed controls and camera counts](results.json)

## How the comparison worked

Eight first-attempt races ran sequentially on one x86-64 Ubuntu worker. Both notebooks used the same organizer practice kit, July 23 practice date and gateway seed. The released notebook passed 550 tests and the trial passed 554. The test runner changed the road layout before loading the game. The contestant received the game pictures, the normal instructions and its currently queued controls. The new rule recognizes a refill when the pictured car crosses a blue square and its health visibly increases. Until it returns to the stripe, it steers past blue squares it cannot reach while scoring. The existing obstacle planner still steers around orange squares. [Registered criteria](registration.md) · [Frozen source change](return.patch)

The gateway drew 600 frames in each 30-second race. Its final decision arrived at frame 596, so the archive contains 4,768 native camera ticks over the eight races. Replaying the exact original participant packets reproduced 1,192 controls. The displayed points come from the game’s scoreboard. In these runs the organizer returned a null raw score and wrote 0.0 to the submission file. [Original Linux races](https://github.com/lucronn/sdcp/releases/download/steering-after-a-refill/eight-races.tar.zst) · [Capture job](https://github.com/lucronn/sdcp/actions/runs/51038956866)

The local Mac comparison also finished 156 and 165. Its original readings were 18.45 seconds and 18.10 seconds back to green. The released Mac capture retained the opening, pictures and controls. The trial also retained the full observation packets. [Mac measurements](mac-result.json) · [Original Mac records](https://github.com/lucronn/sdcp/releases/download/steering-after-a-refill/mac-refill-check.tar.zst)

## Two-minute races and the released notebook

The two-minute tests repeated the score gain on the original road. On the fresh road both drivers’ best visible score was 117 before the last restart. Both ended at 86. Between the two course comparisons, all 2,396 decisions replayed from their original packets. [See the four final game screens](long-finishes.jpg) · [Longer race scores and stock evidence](wider-results.json) · [Original longer recordings, 414 MiB](https://github.com/lucronn/sdcp/releases/download/steering-after-a-refill/wider-races.tar.zst)

Across the other three stock games both drivers made the same 447 moves and saw the same 1,788 camera frames. Blarglike showed 20 points, the Cavebots battle stayed visible for at least 29 seconds and Asteroid Capitalist recorded $540. The installed notebook rebuilt to the same bytes that played the races and passed all 554 tests. [Download the contest notebook](https://github.com/lucronn/sdcp/releases/download/steering-after-a-refill/sdcp-contest.ipynb) · [Download the practice runner](https://github.com/lucronn/sdcp/releases/download/steering-after-a-refill/practice-source.tar.gz) · [Release selection](selection.json)

## Reproduce the measurements

With Python 3.12, a C compiler, libjpeg, patch and zstd, run these commands from the publishing repository. The verifier rebuilds the two notebooks, runs their suites and compares the original controls, pixel counts and score rows. [Archives and checksums](archive.json) · [Published downloads](https://github.com/lucronn/sdcp/releases/tag/steering-after-a-refill)

```sh
python -m pip install -r benchmarks/submission-output/public-roster/owned-reader/arm-linux/requirements.txt
python benchmarks/racing-health/steering-timeline/verify.py /tmp/verify-refill-races
```
