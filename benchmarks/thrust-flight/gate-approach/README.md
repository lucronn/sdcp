# Steering before the next gate

The released pilot and the reader-only trial both crashed at October’s sixth gate. One frame before impact, both planes were 62 original screen pixels above the opening. This trial changes the steering on top of the paired-pillar reader. [Earlier camera comparison](../pillar-reader/) · [Registered test](https://github.com/lucronn/sdcp/issues/123)

## Live flights

Each pilot flew for 45 seconds on each course. The referee counted gates cleared before the first crash. Both trial flights lasted to the cutoff. [Watch the 20-second comparison](flying-the-approach.mp4) · [See March](flying-the-approach.mp4#t=12)

| Course | Released pilot | Steering trial | First crash for the release | Highest confirmed screen score, release → trial |
| --- | ---: | ---: | --- | ---: |
| October 17 | 5 gates | 8 gates | 31.20 s | 77 → 110 |
| March 11, previously unplayed | 0 gates | 8 gates | 10.95 s | 80 → 110 |

One picture before the October crash, the released plane’s center was 62 pixels above the opening. The trial’s center was 20 pixels inside. Both planes were at the same horizontal position. Each game delivered 224 control replies and 896 camera pictures. The released pilot restarted on both courses. Its March screen score of 80 came on its second life. The practice organizer saved a score of zero for each flight. [Pause on the last picture before impact](flying-the-approach.mp4#t=6) · [Camera and timing measurements](results.json)


## Release qualification

| Qualification course | Previous first-flight gates | Trial first-flight gates | Previous at 45 s or first crash | Trial at 45 s or first crash |
| --- | ---: | ---: | --- | --- |
| September | 8 | 8 | still flying | still flying |
| November | 8 | 8 | still flying | still flying |
| December | 8 | 8 | still flying | still flying |
| February | 8 | 8 | still flying | still flying |

The packaged October repeat matched 224 of 224 controls and 896 of 896 pictures. Across the four stock games, all 596 control decisions, their camera pictures and the four on-screen scores matched the previous release. [Four course pairs and repeat](qualification/results.json) · [Stock scorecards](qualification/stock/)

| Stock game | Controls matched | Pictures matched | Pictured score, previous → trial |
| --- | ---: | ---: | --- |
| off_line | 149/149 | 149/149 | 169 → 169 points |
| blarglike | 149/149 | 149/149 | 20 → 20 points |
| cavebots | 149/149 | 149/149 | 29.0 → 29.0 seconds |
| asteroid_capitalist | 149/149 | 149/149 | 540 → 540 dollars |

I released the new steering. The packaged source passed all 544 tests. [Packaged test output](qualification/package-tests.txt) · [Selection record](qualification/selection.json) · [Installed test output](qualification/installed-tests.txt)

## How the trial steers

I used the October release camera and the acknowledged thrust key to estimate vertical motion over one 200 ms turn. On separate February footage, the one-second forecast was within **7.11 screen pixels** for 95% of 187 usable windows. The three-second figure was **8.62 pixels** over 147 windows. These forecasts use the controls actually held during each recorded window. The comparison excludes the loss screen, unreadable plane centers and intervals close to the field edge. [Motion fit and errors](motion.json) · [Camera measurement](motion.py)

In live play, the pilot measures how far the gate moved between successive pictures. It considers short sequences of holding and releasing the climb key, checks whether the aircraft would fit between the visible rims, and sends only the next decision. When it can see a second gate it aims to leave the first moving toward the next opening. When it can see only one, it uses the slower measured descent and faster climb to leave room for either direction. Each decision starts again from the next picture. [Steering change and focused tests](gate-approach.patch) · [544 source tests](source-tests.txt)

## Reproduce the comparison

From the repository root, with Python 3.12, Pillow 13.0.0, NumPy 2.5.5, Polars 2.2.0, patch, a C compiler and libjpeg headers, run the command below. It rebuilds the released pilot, the previous reader-only trial and this steering trial, checks the downloaded trial bytes, repeats the motion fit and rescores the 13 flight recordings and checks the four stock games against the release decision. [Notebook identities and seeds](protocol.json) · [Original games and downloadable trial](https://github.com/lucronn/sdcp/releases/tag/visible-gate-approach)

```sh
python benchmarks/thrust-flight/gate-approach/verify_approach.py /tmp/sdcp-gate-approach
```

For a new live comparison, use the [flight staging instructions](../#reproduce-the-flights) to prepare the original practice kit. Put the frozen notebooks in a directory as `sdcp-contest.ipynb` and `trial.ipynb`. The recorder checks the pinned game and organizer, starts each run separately and uses the order and seeds in the protocol.

```sh
python benchmarks/thrust-flight/pillar-reader/run_games.py /path/to/practice-source /path/to/kits /path/to/generalist-gaming-agent.zip /path/to/notebooks /tmp/new-approach-flights --protocol benchmarks/thrust-flight/gate-approach/protocol.json
```
