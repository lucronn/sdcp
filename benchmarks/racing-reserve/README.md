# How long did the racing lead last?

I tested whether the racer could stay on the scoring stripe with one row missing from its health bar. At 7.4 seconds both notebooks saw the same picture. The current racer steered right. The candidate held its line and led **47–45** a second later. It finished the two-minute trial behind **686–700**. I kept the current racer on Mac and the VPS. [Experiment and selection criteria](https://github.com/lucronn/sdcp/issues/28)

![The two cars at eight seconds and the candidate’s lead throughout the race](stripe.png)

At 12.6 seconds the scores were level at 71. From 17.2 through 18.8 seconds the candidate’s score stayed at 94 while the current racer went from 97 to 103. Across the race, the candidate appeared off the stripe in 26 pictures and the current racer in 13. Both answered all 599 turns and reached the time limit without a race ending or an action error. The points come from the game’s visible counter. The organizer returned no raw score for these local runs. [Turn-by-turn readings](results.json) · [Current racer’s final picture](races/parent/race-peak.jpg) · [Candidate’s final picture](races/candidate/race-peak.jpg)

The 12 generated courses favored the candidate. It won eight, lost four and gained 30 points in total, **12,037 to 12,007**. Both racers finished all 12. The candidate touched obstacles on 519 frames compared with 476 for the current racer, and collected 209 pickups compared with 202. [All 24 control streams](course-runs)

## What changed

The racer samples an 11-by-13 area on the pictured car. When two consecutive turns show the same fill, at least 132 of 143 pixels and below its existing full-health threshold, the candidate accepts the same contact cost it already uses at full health. A menu, unreadable car, change in fill or gap between turns resets the new check. The candidate passed 342 project tests on Mac, 282 on Linux and two boundary and picture tests. [Exact source change](reserve.patch) · [Controls](test_reserve.py) · [Selected notebooks](registries.json)

## Reproduce the result

The first differing reply arrived when 149 frames had run. The organizer applied it at the next decision point, frame 152. An earlier version of the results labeled the arrival frame as the applied frame. The report now retains both clock readings from the original receipt. [First change](results.json)

With Python, Pillow and Polars installed, run `python benchmarks/racing-reserve/check.py` from the repository root and compare its output with `benchmarks/racing-reserve/results.json`. The check rebuilds the generated course pictures, replays every control, reads the race counters from the saved JPEGs and checks each race against the organizer’s original action receipts and Parquet file. [Verification code](check.py)

The scored comparison used the first parent and candidate runs on the same dated track. To inspect what happened after the recorder’s 12-second opening, I ran each notebook for 21 seconds separately. Only pictures whose SHA-256 matched the original scored turn were retained. These short runs supplied pictures only. [Matching pictures](turning-points) · [Recovery script](recover_pictures.py)

To reproduce the candidate from the exact parent notebook, run `python benchmarks/racing-reserve/build.py PARENT.ipynb NEW.ipynb`. The builder verifies the notebook, the single changed cell and the output against the published hashes. [Source identities](identity.json)
