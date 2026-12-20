# What the player saw around a missed turn

The maze player missed five turns after a one-second reply in November. Its journal kept the frame number and JPEG checksum. I could read the timing, but I couldn't replay the picture. The practice runner now accepts `--gap-picture-bytes BYTES` to save the two original JPEGs on either side of a missed turn. The default budget is zero. [November game and original controller log](../../../maze-bank-stairs/nearby-flower/exact-reader/independent/)

![Two original practice games showing the delivered pictures on each side of a missed decision](delivered-pictures.jpg)

In the maze, the organizer counted one missed turn by elapsed wall time. In Cavebots, two missed decision points had already rendered by the time the reply arrived. The four pictures above are the original deliveries, reduced for display. The journal records which frames were missed and which two images were saved. [Original JPEGs and adjacent journal entries](source-turns.tar.xz) · [Timing receipts](replay.json)

One byte changes the result. A budget of **1,253,321 bytes** held all four original JPEGs. With one byte less, the recorder kept the first pair and omitted the second pair in full. Repeating the first pair cost zero additional bytes. The budget covers JPEGs saved by this option across every game and retry in one invocation. Existing practice evidence has its own storage. [Collector](practice_gap_pictures.py) · [Concurrent writes and partial-write recovery checks](test_gap_pictures.py)

## A live check on Linux

I delayed one reply in a separate test copy of the notebook by 650 ms. The actual round trip took **725 ms**. The next picture followed frame 64 at frame 80, leaving three decisions between them. The recorder saved both JPEGs using **888,756 bytes**. Both files matched the independent opening captures byte for byte. The organizer had rendered one of the three missed points and counted two more by elapsed wall time. [Test-only notebook change](delay_fixture.py) · [Original Linux receipts and pictures](linux-native.tar.xz)

In a separate two-minute Cavebots practice with the selected notebook, Linux delivered **574 consecutive turns** and the game counted 573 replies. The organizer reached 115 seconds and exhausted its wall-clock allowance. The recorder used **zero** JPEG bytes. The five seconds lost at the end had no following picture to form a pair. [Linux measurements](native.json)

## The selected notebook on both hosts

Each host played a six-second race and maze with the recorder enabled, then played both games with its default settings. Across those eight games the organizer counted **232 of 232 replies**. The enabled runs saved zero extra JPEG bytes. The default runs produced the ordinary journal and no gap files. The installed practice suites passed **369 tests on Mac** and **309 on Linux**. [Mac records](mac-native.tar.xz) · [Linux records](linux-native.tar.xz) · [Results for each game](native.json)

## Reproduce the recording

Run the selected notebook through the ordinary practice command and add the JPEG budget.

```sh
python practice_notebook.py runs/verified-notebooks/current.ipynb NEW_RUN \
  --official ORGANIZER_KIT --games off_line,blarglike --minutes 0.1 \
  --practice-date 2026-07-23 --hash-frames --gap-picture-bytes 2000000
```

The later turn's `gap_pictures` entry contains the two delivered frame numbers, the missed-point count and both JPEG hashes. A stored image lives at `NEW_RUN/gap-pictures/<sha256>.jpg`. The summary at `NEW_RUN/gap-pictures.json` reports saved JPEG bytes and any omitted pairs. Every new episode starts with an empty previous-picture slot.

Run `python replay.py` to check the archived pairs using the public collector. Supply a path to an installed practice checkout to run the same pairs through its asynchronous observation consumer. `python check_native.py` verifies the ordinary command-line games, original Parquet scores, notebook identities, decision grids, saved images and suite results on both hosts. It requires Polars. [Runner integration](stage.py) · [Native verifier](check_native.py)

For the local suite, use `PYTHONPATH="ORGANIZER_KIT:PROJECT" python -m unittest discover -s tests` from the practice checkout. The initial Linux command omitted the organizer SDK and produced 19 import errors for `gga`. With the SDK on that path, all 309 tests passed.
