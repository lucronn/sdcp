# Flying through the gaps

The previous notebook crashed at the first gate on all three courses. The new player cleared **8, 5 and 8 gates**. Each flight had 45 seconds. [Watch the comparison on Pages](https://lucronn.github.io/sdcp/#milestone-flying-through-the-gaps)

| Course | Notebook | Best gates in one flight | Highest score seen twice | Last pictured score | Clean replies |
| --- | --- | ---: | ---: | ---: | ---: |
| September | Previous notebook | 0 | 23 | 23 | 224 / 224 |
| September | Nearest gate only | 1 | 34 | 34 | 224 / 224 |
| September | Looks one gate ahead | 8 | 110 | 111 | 224 / 224 |
| October | Previous notebook | 0 | 23 | 23 | 224 / 224 |
| October | Nearest gate only | 5 | 77 | 77 | 224 / 224 |
| October | Looks one gate ahead | 5 | 77 | 77 | 224 / 224 |
| November | Previous notebook | 0 | 23 | 23 | 224 / 224 |
| November | Looks one gate ahead | 8 | 110 | 111 | 224 / 224 |

The packaged notebook repeated all 224 controls and all 896 camera pictures on October’s course. Across the four standard games, all 596 controls and decision pictures matched, as did all four scores. Both source suites passed 535 tests. I released the new notebook. [Notebook selection](selection.json) · [Standard game results](stock.json) · [Packaged repeat](repeat.json)

## What the player sees

Sky Runner by Abolfazl Arzandi runs from its original HTML on the public contest gateway. The player sees the screen, a short brief, the key it is holding and the organizer’s input receipts. The game name is hidden from the notebook. Space starts each run. The September brief supplies Space for upward thrust. The October and November briefs supply W. Releasing the key lets the aircraft descend. The notebook uses no game internals. [Upstream game and license](https://github.com/Abolfazl-Arzandi/flying-game/tree/8647c8d1567e2b1c863d1526d1c7769865765e32) · [Exact controls and seeds](protocol.json)

The first trial aimed for the middle of the nearest opening. On the September course its next opening was lower. The plane stayed high until it cleared the first pillar and struck the second one on the way down. The second trial uses the plane’s last two observed heights and both pictured openings. While crossing the first, it stays inside the gap and moves toward the side it needs for the next one. Both trial notebooks were frozen before their October scores were reviewed. The November course was registered before either player saw it. [First trial](trial/thrust_flight.py) · [Two-opening trial](lookahead/thrust_flight.py) · [Registration and first-flight finding](https://github.com/lucronn/sdcp/issues/112)

## How to read the numbers

One gate needs three original pictures. The same pillar must approach the plane, the plane must appear between its rims, and the trailing edge must move behind the plane. The checker follows the column across consecutive frames and records the three JPEG hashes. A photographed Game Over screen separates attempts. The count is the greatest number of witnessed gates in one attempt. [Passage referee](referee.py) · [All camera witnesses](results.json)

The two-opening trial was still flying when September and November ended. In October it cleared five gates and showed Game Over at 31.2 seconds.

The game also awards points as time passes. The release already had 13 points with the first obstacle still ahead, and 23 points at its first crash. The referee reads the printed score independently using labeled September pictures. It requires the same number on two consecutive photographs for the corroborated peak. The September and November trials each showed 110 twice and reached 111 in their last photograph. The table keeps the last reading. The game’s raw score was unavailable and the public organizer saved 0.0 for each flight. The measured gates and printed points are practice results on one external game. [Printed-score reader](scoreboard.py) · [Score wording correction made before testing the trial](https://github.com/lucronn/sdcp/issues/112#issuecomment-7935875795)

## Reproduce the flights

The evidence release contains each game’s original organizer JSON and Parquet, controls, acknowledgments, four-frame camera groups and distinct JPEGs. The check downloads the pinned parent source and notebook, rebuilds both trial notebooks, verifies the originals and recomputes the comparison. From the publishing checkout with Zstandard, patch and Python 3.12 installed run

```sh
uv run --no-project --python 3.12 --with Pillow==13.0.0 --with polars==2.2.0 --with numpy==2.5.5 python benchmarks/thrust-flight/check_release.py /tmp/sdcp-thrust-check
```

For a fresh flight, use the public organizer ZIP, a Playwright installation of Chromium and the released practice environment. Stage the kit, rebuild the trial and run a new 45-second course in a fresh output directory.

```sh
python benchmarks/thrust-flight/prepare.py /path/to/generalist-gaming-agent.zip /tmp/thrust-kit B
python benchmarks/thrust-flight/build.py /path/to/pictured-mining/practice-source.tar.gz /tmp/thrust-source lookahead
python benchmarks/thrust-flight/play.py /tmp/thrust-source /tmp/thrust-kit /tmp/thrust-source/sdcp-contest.ipynb /tmp/thrust-game B lookahead
```

[Original cameras and controls](https://github.com/lucronn/sdcp/releases/tag/thrust-flight-evidence) · [Archive size and checksum](archive.json) · [Parent notebook and practice source](https://github.com/lucronn/sdcp/releases/tag/pictured-mining-controls) · [Pinned practice dependencies](../submission-output/public-roster/owned-reader/arm-linux/requirements.txt)
