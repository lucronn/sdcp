# The flight that ended too soon

A short flight ended with a score of zero. The [previous notebook](../disc-endings/README.md) spent the last 33.8 seconds of the minute looking at Game Over. The next one pressed Space, saw the title return, started a fourth flight and kept playing. [Watch both recordings](../../media/practice-demos/early-flight/retry.mp4)

## Why it stopped

The previous player learned the outline of the title by checking which edges disappeared when it recognized two views of a gate. In the third flight the bird hit the ground before the player could do that. The controller needed those missing edges to recognize the opening again, so it ignored a perfectly legible Game Over.

I added a second way to learn the outline. After an acknowledged launch, most of the same title edges must be missing in two consecutive observations across at least a quarter of the opening. The bird must move vertically while keeping roughly the same size and horizontal position. In the recording it fell 31 pixels in a 320-pixel-wide view. The controller waits for the bird to disappear and Game Over to match in two adjacent pictures. It still checks for the title twice before starting again. [Flight change](flight.patch) · [Replay checks](proof.py)

I replayed the older July camera through the previous notebook. It repeated all 299 decisions, including the final 169 skips. The new notebook kept the first 132 decisions and changed the next one 0.4 seconds after the first confirmed Game Over on the third flight. In the live pair the first 536 camera pictures matched. Both players were looking at the same picture when the new one pressed Space at 26.6 seconds. [Previous decisions](parent.json) · [First change and 21 checks](trial.json)

## Three paired practice games

Both players got the same organizer clock, controls and 928 × 696 camera on each course. I alternated which version played first. A separate [counter](../flapping-gaps/painted-course/counter.py) reads the visible digits in the saved pictures. A new attempt needs a return to the title, an accepted launch and a pictured zero. Each entry below is the highest counter on one flight.

| Course | Earlier flights | Revised flights | Total before → after | Best before → after |
| --- | --- | --- | --- | --- |
| Original, 60 s | 0, 5, 0 | 0, 5, 0, 2, 7 | 5 → 14 | 5 → 7 |
| Fresh A, 45 s | 3, 11 | 3, 11 | 14 → 14 | 11 → 11 |
| Fresh B, 45 s | 5, 1, 4, 0 | 5, 1, 4, 0 | 10 → 10 | 5 → 5 |

Every decision and all 1,792 pictures matched on the two fresh courses. All six runs finished with 1,494 decisions and 5,976 recorded pictures, with no missed decisions or rejected inputs. The practice gateway has no score rule for this game and writes 0.0. These counts come from the pictures. [Frozen courses](freeze.json) · [Independent checks](live.py) · [All six scorecards](comparison.json)

## Verification

The notebook passed 1,112 tests and reproduced all 596 pictures and decisions from the four starter games. The serialized upload was 1,019,353 bytes. Kaggle completed a private offline CPU run. I checked all 36 source cells, rebuilt the helper libraries from the returned notebook, and replayed all 747 flight decisions from the revised player. Every action matched. [Selection](selection.json) · [Starter results](stock-comparison.json) · [Kaggle return](hosted.json) · [Download replay](download.json) · [Replay code](replay.py)

## Reproduce

Use the [previous build instructions](../disc-endings/README.md#reproduce) to create the parent. Run these commands from this directory. The movie archive contains the original pictures used in the comparison film, the score changes, both picture indexes and the action logs. The film requires Pillow, FFmpeg and the tracker fonts.

```sh
python -I -B build_flight.py ../disc-endings/trial/sdcp-contest.ipynb "$SOURCE" "$KIT" .. trial
python -B film_retry.py render retry.zip ../../site/fonts retry.mp4
```

[Download the film sources](retry.zip) · [Movie builder](film_retry.py) · [Notebook builder](build_flight.py) · [Issue 370](https://github.com/lucronn/sdcp/issues/370)

The full six-run camera directories are required for the independent score and notebook replays. With the original practice kit, calibration pictures and the directories named in [the referee](live.py), run the following commands. The local replay uses the released source. The private replay uses the exact notebook returned by Kaggle.

```sh
python -B live.py compare "$RUNS" .. freeze.json pairs checked.json
python -I -B replay.py . "$COURSE_KIT" .. rebuilt-replay.json --local
python -I -B replay.py . "$COURSE_KIT" .. returned-replay.json
```
