# Reproducing all 2,999 April maze decisions

At 2 minutes 16 seconds, the screen reader saw the stairs and the score but couldn’t locate the player. The live contestant waited. The old recorder threw away the partial board, so an offline run could check only the first **679 decisions**.

The recorder now saves the cells and counters it could read. On the same April 24 board, that one record cost **685 bytes**. A fresh build of the frozen navigator reproduced **2,999 of 2,999 controls**, including the wait. Changing the expected answer to “left” in a copy of the ledger made the verifier fail at precisely that turn. [Original replay](old-prefix.json) · [Complete replay](diagnostic-replay.json) · [Altered-answer check](negative-control.json)

| Ten-minute run | Practice score | Clean replies | Saved JPEGs | Added partial readings |
| --- | ---: | ---: | ---: | ---: |
| First attempt | 10,320 | 2,999 | 161 | 0 |
| Recorder diagnostic | 10,320 | 2,999 | 161 | 1 |

Every delivered JPEG digest, action, motion board and score panel matched between runs. All 161 saved JPEGs matched by name, length and digest. The live contestant received **1.40 GB of JPEG data**. To reproduce its choices offline, the verifier used the first 60 delivered pictures, then 2,938 complete board readings and one partial reading. Each replayed turn received the organizer’s recorded acknowledgement of the previous move. [Measurement](measurement.json) · [Image inventory](jpeg-inventory.json) · [Original diagnostic game](april-reading-diagnostic.tar.xz)

A separate April 17 first attempt needed **95** partial readings. The old format stopped after 404 decisions when the partial readings were withheld. With them, the same notebook matched all 2,999 controls. They added 61,908 bytes in total. [April 17 measurement](april-17/measurement.json) · [April 17 opening pictures](april-17/opening-images.tar.xz)

## Reproduce it

From this directory, run `python measure.py` with Pillow and Polars to verify the two public game archives, opening pictures, scores, field size and control digests. To run the navigator itself, supply the matching candidate notebook and the official kit directory containing `games.json`, `gga/` and `kaggle_evaluation/`. Use the practice Python environment and a C compiler for the notebook's six native helpers.

```sh
python replay.py "$BOOK" ../april-regression-candidate.tar.xz "$KIT" --opening-images opening-images.tar.xz
python replay.py "$BOOK" april-reading-diagnostic.tar.xz "$KIT" --opening-images opening-images.tar.xz
```

Both commands use the same notebook and original opening pictures. The first stops at frame 2,720. The second matches through frame 11,996. The recorder runs after the contestant has issued its reply. [Source change and regression test](recorder.patch) · [Opening pictures](opening-images.tar.xz) · [Registered experiment](protocol.md)
