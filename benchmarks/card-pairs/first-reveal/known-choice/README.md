# Waiting for a card it remembers

The first timing trial tried a new square when its early picture of a truck failed to match the truck in memory. This version waits for another reading if it remembers available cards and none of them matches. It can still move early when it recognizes a partner or has no remembered alternatives. [Watch the side-by-side games](remembered-cards.mp4) · [Jump to the truck](remembered-cards.mp4#t=5.8) · [First timing trial](../) · [Registered criteria](https://github.com/lucronn/sdcp/issues/100)

| Shuffle | Released clicks | Revised clicks | Released pairs verified | Revised pairs verified | Released chooser return | Revised chooser return |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A, original truck board | 14 | 14 | 4 / 5 | 4 / 5 | 38.1 s | 36.9 s |
| C, reserved | 14 | 14 | 2 / 5 | 2 / 5 | 37.3 s | 36.5 s |
| D, reserved | 14 | 14 | 4 / 5 | 4 / 5 | 37.3 s | 35.9 s |

On the original board, the first trial took 41.50 seconds and 16 clicks. The revised player finished in 36.90 with 14 clicks. I reused the released player’s original A game and played the other five one-minute games through the normal gateway on the Mac. On each board the two notebooks chose the same 14 squares in the same order. Replay reproduced all 1,794 controls across the six recordings. In the film the ring marks an accepted click. [All timings and pictured pairs](results.json) · [Original input replay results](replays.json) · [Five new launches](launches.json)

The scorer verified 2 of 5 pairs on C and 4 of 5 on D. The release test required all five on at least one fresh board. I kept the released notebook. [Selection record](selection.json)

The match scorer requires two clicked cards with matching printed faces, followed by two empty squares. The chooser time is the first of two pictures whose central three quarters match the opening chooser pixel for pixel. These report different observations. The organizer supplied no raw score for this anonymous practice fixture. [Scoring code](verify_guard.py) · [Fixture and original artwork credits](../../deck-choice/) · [Notebook source change](guard.patch)

## Four pairs the scorer missed

After the release decision I checked the uncredited pairs in the revised player’s original pictures. On C, two buses, two ambulances and two trains appeared together and then left empty squares. On D, another pair of buses did the same. The scorer rejected the face comparison on two consecutive pictures for every pair shown here. The registered counts were two on C and four on D. [Original photograph IDs and times](uncredited-prints.json) · [Reproduce the crops](check_prints.py)

![Four matching vehicle prints and the same squares after each pair disappeared](uncredited-prints.png)

## Reproduce

Use Python 3.12 or newer with NumPy, Pillow, Polars, FFmpeg, ffprobe, a C compiler and libjpeg development headers. From this directory, `python rebuild_guard.py` rebuilds the two successive trial notebooks and checks their exact bytes. Run `python verify_guard.py` to reconstruct the scorecards and release decision and `python film_guard.py` to compare the film against the original pictures. The captures retain each same-seed release and store only missing JPEGs in the corresponding trial. [Original release A](../parent-a/capture.tar.gz) · [Revised A](trial-a/capture.tar.gz) · [Release C](parent-c/capture.tar.gz) · [Revised C](trial-c/capture.tar.gz) · [Release D](parent-d/capture.tar.gz) · [Revised D](trial-d/capture.tar.gz)

With the extracted public organizer SDK, `python rebuild_guard.py --output /tmp/guarded-cards --sdk /path/to/sdk` also runs the source suite. Re-execute a game with `python replay_guard.py trial-c /path/to/sdk /tmp/guarded-cards`. For the two isolated decision checks, use `trial-a` with `--at 84` or `--at 264`. Those checks reproduce the first trial’s recorded actions up to the named decision, then apply the revised rule. [The two inspected decisions](screen.json)
