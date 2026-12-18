# Which blue marks can the racer collect?

The blue squares in Off Line restore the car’s health. After the car collects one, blue fragments remain on the road. I tested requiring a solid five-by-five center before the racer would steer toward a blue mark. [Experiment and selection criteria](https://github.com/lucronn/sdcp/issues/29)

![An intact pickup, the fragments after collection and a partly hidden pickup](pickups.png)

In the archived game, the reader kept all 51 blue pixels of an intact pickup and all 57 pixels of a second pickup across the road. Immediately after collection it kept 34 of 82 pixels in the first area. One turn later it rejected all 88 blue pixels in the debris there. [Original pictures and pixel counts](optics.json)

## The two-minute organizer runs

| Practice setup | Current driver | Candidate | Decisions per driver |
| --- | ---: | ---: | ---: |
| 2026-10-27 | 702 | 704 | 599 / 599 |
| 2026-10-28 | 691 | 693 | 599 / 599 |

Each race reached two minutes with zero missed turns, race endings or action errors. The points are corroborated by the game’s score counter. The organizer returned no raw score in these local runs. [Score receipts and both opening sets](races)

On the first setup, both entrants received the same first 24 pictures. At 4.8 seconds, each saw the car just below a collection burst. The current racer requested four frames down. The candidate waited. Both replies arrived at frame 97 and took effect at frame 100. The car’s position differed in the next sampled picture, at frame 104. [Common picture at frame 96](races/a/parent/opening/00096.jpg) · [Original driver at frame 104](races/a/parent/opening/00104.jpg) · [Candidate at frame 104](races/a/candidate/opening/00104.jpg)

A separate short run reproduced the first 24 scored JPEGs and the applied control history. Replaying the captured inputs reproduced both drivers’ decisions. Restoring just the 70 visible blue pixels in the collection burst made the candidate choose the same four-frame downward move as the current driver. [Participant input packets and replay](matched-inputs) · [Capture and replay code](opening_inputs.py)

The two runs used different seeds. The opening obstacle samples matched. While the controls were still identical across seeds, I found the same incoming solid objects through 4.8 seconds for the current driver and 11.4 seconds for the candidate. I could verify two seeded setups. Whether they produced distinct tracks beyond those openings remains unverified. [Layout and control comparison](results.json)

## Why I kept the current driver

Both drivers finished all 12 generated courses. The current one scored **12,165** and the candidate scored **12,161**. Eleven courses tied. On the course that accounted for the loss, an orange obstacle hid part of a real pickup. The candidate ignored the 35 visible blue pixels in that area and moved left. Restoring only those pixels made it choose the original driver’s move on the exact same picture. The other two courses with a changed move also had a real pickup only partly visible. [The three pictures](course-pictures) · [Actions, scores and changed pixels](course-pictures.json)

The frozen candidate passed the same three picture and boundary tests on both hosts, along with 342 Mac project tests and 282 Linux project tests. An early development build skipped a footprint query at full health and failed the existing footprint test. I restored that query before the candidate drove any comparison race. [Source change](pickups.patch) · [Early test failure](development-suite.log) · [Selected notebooks](registries.json)

## Reproduce the checks

From the repository root with Python, Pillow and Polars, run `python benchmarks/racing-pickups/qualify.py` and compare the output with `benchmarks/racing-pickups/results.json`. It verifies all four runs against the organizer's raw receipts and score pictures, and regenerates every JPEG and control outcome for the 24 generated trials. [Full results](results.json)

With the parent notebook, run `python benchmarks/racing-reserve/build.py PARENT.ipynb NEW.ipynb --evidence benchmarks/racing-pickups --patch pickups.patch`. With its extracted candidate runtime and the organizer kit, run `python benchmarks/racing-pickups/test_pickups.py RUNTIME OFFICIAL` and `python benchmarks/racing-pickups/course_pictures.py --runtime RUNTIME --official OFFICIAL` to exercise the candidate on the original and restored pixels. [Frozen identities](identity.json)
