# Five points on a familiar road

The stripe check gained five points on the known course. It tied all four unseen courses. The test required a win on at least one new road and agreement between the original practice log and the full camera. Road B failed the score check for both drivers. I kept [faint-piece-colors](https://github.com/lucronn/sdcp/releases/tag/faint-piece-colors) selected. [Criteria registered before play](protocol.md) · [Decision](results/qualification.json) · [Ten first attempts](https://github.com/lucronn/sdcp/actions/runs/52073754273)

## What happened on each road

Each pair lists the selected notebook first, then the stripe check. Points are the best visible score in ten minutes of public SDK practice. Green counts pictures with a green stripe over the full run, including play after a crash. Each game supplied 11,996 pictures at 20 frames per second.

| Road and seed | Original log | All pictures | Green frames | Crashes |
| --- | ---: | ---: | ---: | ---: |
| [Known · 1384960287](results/repeat/) | 3,443 / 3,448 | [3,443 / 3,448](scores/followup/repeat.json) | 11,423 / 11,440 | 0 / 0 |
| [A · 2042165414](results/a/) | 2,079 / 2,079 | [2,079 / 2,079](scores/followup/a.json) | 11,398 / 11,398 | 1 / 1 |
| [B · 3133196726](results/b/) | 2,123 / 2,123 | [2,124 / 2,124](scores/followup/b.json) | 11,128 / 11,128 | 1 / 1 |
| [C · 1040288303](results/c/) | 2,351 / 2,351 | [2,351 / 2,351](scores/followup/c.json) | 11,504 / 11,504 | 1 / 1 |
| [D · 887404446](results/d/) | 3,450 / 3,450 | [3,450 / 3,450](scores/followup/d.json) | 11,480 / 11,480 | 0 / 0 |

On the known road both drivers saw the same picture at 419.80 seconds. The selected notebook pressed Right for two ticks. The trial waited. The pictures first differed five ticks later. There were 110 different decisions in total. The stripe check gained seven, three and seven green frames in the three intervals identified earlier, adding up to **0.85 seconds**. [Previous observations](../one-step-in-reserve/late-turns.json) · [New commands and intervals](results/repeat/stripe-difference.json)

On roads A, B and C the two drivers made identical moves and saw identical pictures. On road D the stripe check first skipped a one-tick left turn at 430.40 seconds. Nine decisions changed. Both drivers still recorded 11,480 green frames and scored 3,450. [Road A](results/a/stripe-difference.json) · [B](results/b/stripe-difference.json) · [C](results/c/stripe-difference.json) · [D](results/d/stripe-difference.json)

The original standard course gain was three points and eight green frames. Both previous unseen courses tied. The follow-up reproduced the selected driver's commands and measurements on the known road. All eight course openings were distinct. [Earlier six pairs including three other games](../late-departures/results/qualification.json)

## The last point

Both drivers on B showed 2,123 at frame 7,472. The score changed to 2,124 one frame later. The final card also reads 2,124, although the digit reader rejected it. Both recordings contain the same JPEGs for these three frames. [Original log and corrected readings](scores/followup/b.json)

| Last decision | Next picture | Result card |
| --- | --- | --- |
| ![2,123 at frame 7472](scores/b-7472.jpg) | ![2,124 at frame 7473](scores/b-7473.jpg) | ![2,124 at frame 7475](scores/b-7475.jpg) |

The revised observer read 16 extra pictures in these ten races and five in the previous eight. All 18 peak scores matched a pass over all 215,928 supplied pictures using the same digit reader. The comparison checks which pictures the scorer samples. If several pictures show the same peak, the first occurrence can precede the saved decision picture. [Eight earlier races and the live checks](finish.md) · [Ten new races](scores/followup/) · [Watch the first missed point](https://lucronn.github.io/sdcp/#milestone-the-point-between-two-decisions)

## Recheck the evidence

The runner delivered all 29,990 replies and recorded all 29,980 subsequent receipts. The notebooks reproduced every control from their own recordings. The release holds the five new paired recordings under the prefix `followup-`. Each result directory includes the download URL, SHA-256, original run identifiers and both audits. [Recordings and candidate](https://github.com/lucronn/sdcp/releases/tag/green-stripe-check) · [Original file hashes](original-assets.json) · [Native runner](native.py)

On a separate fixed recording of eight games both notebooks made the same 1,192 decisions. I replayed the four public starters on their own and got the same 596 commands again. The older driver that made the recording chose 12 different moves, all in Warehouse. [Eight-game comparison](mixed.json) · [Replay code](mixed.py)

From this directory, use the [patched practice source and competition kit](finish.md#reproduce-the-check). The first command checks the selection rules against the original audits. The second downloads all five pairs and compares the revised observer with every picture.

```sh
python3 -B verify.py results
python3 -B check_finish.py "$SOURCE" "$KIT" rebuilt repeat a b c d --results results
```
