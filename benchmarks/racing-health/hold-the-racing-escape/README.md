# Holding the escape for another 0.20 seconds

On Off Line road 507116, the car steered left of an orange obstacle. On its next decision it steered straight back. I changed just that second reply on two separate lives. On the fifth, the car reached the two-minute limit with **328 points**. The same car had crashed at **93** when it turned back. On the first life it went from 59 to 85 and lasted 5.90 seconds longer. Both original controls reproduced all 599 decisions and 2,396 pictures. [Watch the synchronized cameras](escape.mp4#t=0.1) · [Scorecards](scorecards.png) · [Every measured turn and gauge](results.json)

| Changed life | Selected driver | Turn left once | Hold the escape for one more decision |
| --- | --- | --- | --- |
| First | 95, crash at 16.65 s | 59, crash at 10.85 s | 85, crash at 16.75 s |
| Fifth | 61, crash at 71.70 s | 93, crash at 77.45 s | 328, finish at 120 s |

The first changed pictures arrived at game clocks 2.65 s and 63.45 s. The changed reply moved up for four ticks. By the first three consecutive clear views of both cars, the gauge read **13 of 16 rows** on each held escape and **8 of 16** on each one-turn control. After the intervention each notebook made its own decisions. Scores in the table are from the game screen. The organizer practice gateway returned null and saved zero. [Registered second turns](https://github.com/lucronn/sdcp/issues/174) · [Frozen original-camera replay](frozen.json)

## Can the notebook find the escape itself?

The experimental notebook looks for a short outward move followed by a turn back toward the green scoring stripe. It checks whether the already queued moves are clear and the return would cross a moving orange obstacle. It searches the visible road for a one-second route. One decision later it checks the accepted keys, measures the orange motion again from the new picture, and replans. The same notebook drove both roads. [Camera decision code](camera_driver.py) · [Footprint and path search](../refill-reach/pictured_escape.py)

| Practice road | Selected best | Camera-driver best | Selected crashes | Camera-driver crashes | Replies changed on its own pictures |
| --- | ---: | ---: | ---: | ---: | ---: |
| 507116 | 97 | 106 | 8 | 7 | 12 |
| 160215 | 677 | 678 | 0 | 0 | 2 |

On the clean road both cars reached the time limit. After the obstacle passed, the selected car showed 12 of 16 gauge rows. The camera driver showed 15. On the eight-crash road the first clear reading after the opening went from seven to 13. It still crashed seven times. Across these two races the 14 changed replies took 19.6 to 40.5 ms end to end. Every clock completed on the first attempt. [Eight full race records](results.json) · [Notebook identities](builds.json)

On recorded inputs from **27 previously tested roads**, the candidate agreed with the selected driver on 16,165 of 16,173 replies. Seven of the eight disagreements were on 507116 and one was on 160215. Decisions made from the driver's own new pictures are counted separately in the table. The candidate also matched all 447 recorded decisions in Blarglike, Cavebots and Asteroid Capitalist. [27-road replay](archived-panel.json) · [Other public game checks](compatibility.json)

## Eight roads drawn after the notebooks were frozen

Both drivers scored **4,747 combined best-life points**, crashed twice and finished six roads without a crash. All 4,792 decisions and 19,168 game pictures matched between drivers. All 16 practices completed their two-minute clocks on the first attempt. The candidate needed a score gain on a new road to qualify. The contest download stays on the previously selected driver. [Registered selection rule](FRESH.md) · [Complete comparisons](fresh.json) · [Two crash scorecards](fresh-scorecards.png) · [Selected notebook](https://github.com/lucronn/sdcp/releases/tag/racing-before-the-descent)

| Road | Selected best | Camera-driver best | Crashes per driver |
| --- | ---: | ---: | ---: |
| 242189 | 654 | 654 | 0 |
| 736006 | 665 | 665 | 0 |
| 165184 | 645 | 645 | 0 |
| 230145 | 665 | 665 | 0 |
| 341528 | 678 | 678 | 0 |
| 680897 | 378 | 378 | 1 |
| 820648 | 391 | 391 | 1 |
| 601194 | 671 | 671 | 0 |

The portable source rebuilt the tested notebook byte for byte. All 761 packaged tests passed after installation and the six native helpers compiled. On the Mac, all four public games completed their 30-second openings. All 596 controls and all 596 decision pictures matched the selected notebook. [Mac circuit measurements](mac-openings.json) [Package receipt](package.json) · [Source and notebook download](https://github.com/lucronn/sdcp/releases/tag/racing-held-escape)

On the two fresh roads where both cars crashed, the recorded cameras show a different short route before the first crash. I registered one steering change on each road for a separate test. [Two original pictures and projected routes](next-turns.json) · [Follow the next experiment](https://github.com/lucronn/sdcp/issues/175)

## Reproduce the race comparisons

From this directory, use Python 3.12+, NumPy, Pillow, Polars, zstd, a C compiler and the organizer kit containing `gga`. Download the native source archives into one directory. Use a new output directory when rebuilding. The checker verifies the 102 organizer files, notebook bytes, accepted keys, complete clocks, camera prefixes, scores and the portable-mask fallback.

```sh
gh release download racing-held-escape -R lucronn/sdcp -p '*.tar.zst' --dir /tmp/held-input
gh release download racing-first-contact-road -R lucronn/sdcp -p control.tar.zst -p escape-first.tar.zst -p escape-fifth.tar.zst --dir /tmp/held-input
gh release download racing-before-the-descent -R lucronn/sdcp -p descent1.tar.zst -p practice-source.tar.gz --dir /tmp/held-input
python verify.py /tmp/held-input /tmp/held-input/practice-source.tar.gz /path/to/organizer-kit /tmp/held-rebuilt
python verify_fresh.py /tmp/held-input /tmp/held-rebuilt /path/to/organizer-kit
```

[Original downloads](https://github.com/lucronn/sdcp/releases/tag/racing-held-escape) · [Familiar-road archive receipts](archives.json) · [Fresh-road archive receipts](fresh-archives.json) · [Build the experimental notebook and source package](package_driver.py)
