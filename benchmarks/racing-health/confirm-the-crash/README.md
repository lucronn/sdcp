# Wait for the same crash score twice

The selected Off Line driver switches to a wider line after its first crash scorecard. That saved twenty lives on one road. On another it turned a 374-point finish into a second crash. The new driver waits for two consecutive driven lives to show the same score digits before switching. Holding a scorecard on screen counts once. An unreadable result between lives clears the pending match. Starting a new episode clears the memory. [Earlier races](../after-result-card/fresh-roads/) · [Participant change](planner.patch) · [Issue 168](https://github.com/lucronn/sdcp/issues/168)

## Waiting fixed one road and cost 180 points on another

On road 231277, switching after the first crash gave **260 points and 2 crashes**. Waiting for the same score twice gave **374 points and 1 crash**. On 669952, the first-crash driver got **657 points and 1 crash** and the two-score driver got **624 points and 2 crashes**. The candidate finally switched at 11.4 seconds, after scoring 30 twice.

On 16 new roads, the first-crash driver earned **9,964 points** and crashed **3** times. The two-score driver earned **9,784 points** and crashed **4** times. Each driver had two minutes per road. I added up its best life on each. The scores tied on 15 roads. On the other, the first-crash driver reached 417. The candidate crashed at 237, then 233, and kept waiting for a match. It never switched on any of the new roads.

I kept the first-crash driver as the contest download. Across seven familiar roads the totals were 3,107 and 3,188 points, with 9 and 9 crashes, respectively. On the 13 clean new roads, all 31,148 pictures and 7,787 steering decisions matched. The 16 new starting layouts differed from all 110 previously checked layouts. The first run on 669952 missed two of 599 decisions. Both drivers answered all 599 on the repeat. The release includes both recordings.

The installed practice package passed 755 tests. Each notebook answered 596 decisions across the four stock openings on macOS. The three paired Ubuntu openings and 746 decisions from archived games also matched. Both standard save layouts executed 25 cells and wrote the expected placeholder. These are practice-game scores read from the pictures. The organizer supplied no raw leaderboard score for the races.

[Watch the paired races](two-scores.mp4) · [Measured outcomes and switch frames](results.json) · [The printed scores](scorecards.png) · [Organizer and save checks](stock.json) · [Decision](qualification.json) · [Archive checksums](archives.json) · [Download the original runs](https://github.com/lucronn/sdcp/releases/tag/racing-repeated-score-trials)

### Seven familiar roads

| Road | First-crash best | Two-score best | First-crash crashes | Two-score crashes | Two-score driver switched at |
| --- | ---: | ---: | ---: | ---: | --- |
| 231277 | 260 | 374 | 2 | 1 | Never |
| 669952 | 657 | 624 | 1 | 2 | 11.4 s |
| 846395 | 665 | 665 | 0 | 0 | Never |
| 518136 | 371 | 374 | 1 | 1 | Never |
| 501688 | 246 | 242 | 2 | 2 | Never |
| 117802 | 558 | 559 | 2 | 2 | Never |
| 519757 | 350 | 350 | 1 | 1 | Never |

### Sixteen new roads

| Road | First-crash best | Two-score best | First-crash crashes | Two-score crashes | Two-score driver switched at |
| --- | ---: | ---: | ---: | ---: | --- |
| 877986 | 414 | 414 | 1 | 1 | Never |
| 291332 | 680 | 680 | 0 | 0 | Never |
| 236983 | 683 | 683 | 0 | 0 | Never |
| 777545 | 340 | 340 | 1 | 1 | Never |
| 431685 | 681 | 681 | 0 | 0 | Never |
| 972519 | 684 | 684 | 0 | 0 | Never |
| 258664 | 673 | 673 | 0 | 0 | Never |
| 916051 | 703 | 703 | 0 | 0 | Never |
| 369356 | 669 | 669 | 0 | 0 | Never |
| 897796 | 667 | 667 | 0 | 0 | Never |
| 140916 | 417 | 237 | 1 | 2 | Never |
| 635122 | 680 | 680 | 0 | 0 | Never |
| 794443 | 675 | 675 | 0 | 0 | Never |
| 751805 | 668 | 668 | 0 | 0 | Never |
| 795007 | 680 | 680 | 0 | 0 | Never |
| 126883 | 650 | 650 | 0 | 0 | Never |

## Registered comparison

Give the two frozen notebooks two minutes each on seven familiar roads and sixteen independent roads on Ubuntu. The familiar set includes 231277, 669952, the clean pilot control, the earlier one-crash control and all three roads where the last fresh-road comparison changed steering. Draw the first sixteen unopened six-digit numbers using Python Random seeded with 202612231932 and randrange(100000, 1000000). Skip duplicate draws and standalone numbers already appearing in versioned racing-health Markdown, Python, CSV or JSON as of ab7dd221. Alternate the starting notebook across the schedule. [All road numbers](courses.json) · [Both build identities](builds.json)

On 231277 require a best life of at least 374 and at most one crash. On 669952 allow at most two crashes and require at least 90 percent of the selected driver's best-life score. Across the seven controls require higher total best-life points with no more crashes. Across the sixteen new roads require at least as many total points, no more crashes, and matching controls and pictures on every clean finish. Report all per-road gains and losses, plus when the new rule actually fired.

Require identical first lives through the first pictured result, or the whole run on a clean course. Each two-minute run must deliver all 599 replies and 2,396 camera frames. Retain incomplete originals and allow one paired repeat for a missed clock. A release decision also requires the installed participant tests, other games and organizer save layouts to pass.

## Replay the measurements

From this study directory, use Python 3.12, Pillow, NumPy, Polars and zstd. The kit argument points to the extracted public competition bundle containing the gga directory. Download all assets into an empty directory and unpack the candidate source. The checker verifies the archive sizes and hashes, restores the original game packets and replays each steering decision.

```sh
gh release download racing-repeated-score-trials --repo lucronn/sdcp --dir /tmp/two-score-assets
mkdir /tmp/two-score-driver
tar -xzf /tmp/two-score-assets/practice-source.tar.gz -C /tmp/two-score-driver
python measure.py /tmp/two-score-races /tmp/two-score-driver /path/to/organizer-kit --restore /tmp/two-score-assets
```
