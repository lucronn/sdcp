# Watching the road speed up

The Off Line racer gets a steering request every four frames. When the road speeds up between requests, the average over those four frames can lag behind the car. I changed the driver to check the last three camera pictures already in hand when the coarse speed changes. It uses the newer rate only when two successive movements agree. [Participant change](planner.patch) · [Registered experiment](registration.md)

At 68.2 seconds on the Ubuntu development road, an orange block moved 108 pixels in the next 0.6 seconds. The old forecast missed its center by 18 pixels. The new forecast landed exactly on it. At the very next steering opportunity, four frames after the forecast, the two misses were 6 / 0 pixels. Each car could then revise its steering. The replay holds the original predictions fixed and shows where the block went. This is the development example with the largest measured reduction in error. [Watch the replay](https://lucronn.github.io/sdcp/#replay-f7594239b16bc36e) · [Frame numbers and measured positions](film.json)

## What happened on new roads

On the four new roads, I could check 15 individual block predictions where the drivers disagreed by tracking each for 12 frames. The average miss fell from **10.03 pixels to 0.10**. Counting the unchanged forecasts as well, the average miss was **0.36 / 0.33 pixels** over 6,125 landmark observations. The trial scored higher on Road A. None of its changed forecasts had a landmark that met the 12-frame matching rule. Each observation counts one tracked block at one forecast time. The same block can appear on multiple steering requests. A pixel here is one pixel on the normalized 256 × 256 playfield.

Across four new roads the trial scored higher on 1, tied on 1 and scored lower on 2. On the unmodified ten-minute course the previous and trial notebooks scored **3,530 / 3,529**. I kept the previous contest notebook selected. The previous driver and trial recorded 0 / 0 crashes across the four new roads. Both ten-minute scores cleared the starter’s 781-point reference and reached its practice cap. Promotion required at least 20 scorable changed landmarks, wins on two courses, and no score losses. [Qualification and decision criteria](qualification.json) · [Pinned organizer rule](../../practice-score-references/organizer.json)

| Host and road | Seconds | Best points, previous / trial | Crashes, previous / trial | Measured changed landmarks | Mean miss in pixels, previous / trial |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mac · Development 606156 | 120 | 410 / 410 | 1 / 1 | 1 | 18 / 0 |
| Ubuntu · Development 606156 | 120 | 665 / 665 | 0 / 0 | 6 | 8 / 0 |
| Ubuntu · Unmodified | 600 | 3,530 / 3,529 | 0 / 0 | 8 | 13.38 / 0.25 |
| Ubuntu · Road A · 129708317 | 240 | 1,382 / 1,383 | 0 / 0 | 0 | — / — |
| Ubuntu · Road B · 533108179 | 240 | 1,346 / 1,343 | 0 / 0 | 7 | 10.29 / 0 |
| Ubuntu · Road C · 720426541 | 240 | 1,382 / 1,382 | 0 / 0 | 4 | 6.12 / 0.38 |
| Ubuntu · Road D · 901187262 | 240 | 1,351 / 1,350 | 0 / 0 | 4 | 13.5 / 0 |

Each player ran in its own organizer process. The four new course seeds and four-minute clocks were registered before their first runs. The unmodified course kept its full ten-minute clock. The primary score is the highest corroborated HUD score in one life. The organizer returned no raw score and saved 0.0 for these offline practice races. [Complete Ubuntu scorecards](ubuntu.json) · [Mac scorecard](mac.json) · [Original Linux runs](https://github.com/lucronn/sdcp/actions/runs/51973843978)

## How the movement was checked

I replayed both frozen planners on every original control camera and wrote down their estimated speeds before grading the later images. For each forecast, the verifier follows each visible orange block forward 12 native frames. It requires a unique matching shape and column going forward and backward at every step. Ambiguous or lost blocks are excluded. Unchanged estimates remain in the all-forecasts figure. [Forecast verifier](forecast.py) · [Ambiguity tests](test_forecast_tracks.py)

The first different steering request on the unmodified road came at 169.2 seconds. The first different applied key arrived at 169.4 seconds. The first different picture arrived at 169.45 seconds. On that original picture, changing just the trial’s speed reading from 16.5 back to 16 pixels per frame reproduced the previous steering. [Steering and picture comparison](evaluate.py) · [Change one speed reading](intervene.py)

The driving clip shows Road B, the first new road in registration order on which the trial lost points and changed steering. Both cameras were still identical at 209.6 seconds when the drivers chose different moves. The trial pressed Right one frame earlier. The games ended at 1,346 / 1,343 best points, with 301 / 310 pictured frames off the scoring stripe. Across the four new roads, putting back only the old speed on the first revised decision reproduced the previous steering on 4 roads. [Driving clip](https://lucronn.github.io/sdcp/#replay-f7594239b16bc36e) · [Paired scorecards](ubuntu.json)

On the 2,999 original control requests from the ten-minute road, the new check ran 19 times. It read 38 earlier images already supplied with those requests. All road-speed checks combined read 2,853 earlier pictures in the previous driver and 2,891 in the trial. These counts cover the speed measurement only. [Image-read counts](stock-image-reads.json) · [Count the reads](image_work.py)

Across the seven pairs, the original observations before or at the first revised steering request varied only in `last_action.received_frame`, `last_action.run_frame`, `last_action.wall_latency_s`. The scorecards give packet differences, requested moves, applied keys and first differing camera frames separately.

The installed trial passed 939 tests and built six native helpers. Replaying all seven live pairs reproduced 17,986 of 17,986 steering decisions. On the separate Mac starter circuit the other three games matched on 447 pictures and 447 steering or action replies. [Installed tests](installed-tests.txt) · [Mac starter circuit](mac-starters.json)

## Recheck the original games

Use Python 3.12, a C compiler, libjpeg, zstd and the [practice dependencies](../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt). Run these commands from this directory, with a new race directory for each pair.

    python reproduce.py mac development /tmp/race-cache /tmp/road-mac
    python reproduce.py ubuntu stock /tmp/race-cache /tmp/road-stock
    python image_work.py /tmp/road-stock stock
    python reproduce.py ubuntu fresh-b /tmp/race-cache /tmp/road-b
    python starters.py mac /tmp/race-cache

The other Ubuntu cases are development, fresh-a, fresh-c and fresh-d. The stock case restores separate original control and trial downloads. [Notebook and original recordings](https://github.com/lucronn/sdcp/releases/tag/racing-scroll-between-turns) · [Asset sizes and digests](archives.json) · [Selection issue](https://github.com/lucronn/sdcp/issues/274)
