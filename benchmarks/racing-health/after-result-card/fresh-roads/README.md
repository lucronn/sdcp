# Does the retry help on unfamiliar roads?

The Mac pilot rescued a road that cost the selected driver 21 lives and preserved a clean finish on another. This round tests the exact same notebooks on 16 new road layouts in the organizer's Ubuntu practice environment. Four familiar roads provide controls, including two other roads on which the selected driver previously crashed once. [Pilot replay and frozen builds](../) · [Sixteen road IDs](../courses.json) · [Four controls](controls.json)

## Sixteen new roads, three extra points

I gave each driver two minutes on 16 roads neither had practiced. The retry driver won four points on one, lost one point on another and tied the other 14. Adding up each road’s best score gave **9,956** for the previous driver and **9,959** for the retry. Both crashed **five times**. On the 13 roads the previous driver finished cleanly, all **31,148 camera frames** matched.

On four familiar roads, crashes fell from **23 to 4**. One road accounted for the biggest gain, from **21 crashes to one**. Another got worse. The previous driver crashed once and scored **374**. The retry crashed twice and peaked at **260**.

I selected the retry driver as the new contest download. It still waits for a visible scorecard before changing its line. Both notebooks answered all 596 decisions in the four public-game openings on the Mac. Ubuntu matched every decision in the other three games and wrote the expected placeholder in both Kaggle save layouts.

On the 16 fresh roads, each notebook answered 9,584 decisions and received 38,336 camera frames. The 16 opening layouts differed from one another and all 94 archived layouts checked. Across all 20 paired roads, the controls and pictures matched up to the first result card or the end of a clean run. Two original pairs missed one and two decisions, respectively. The paired repeats completed every scheduled decision. All originals are in the release.

All six native helpers loaded in both Ubuntu saves. Both ran 25 notebook cells. The downloaded practice package passed 752 tests. The normal contest source rebuilt the same notebook bytes and passed 754 tests. The scores in this report were read from the game screen. The public organizer returned no raw leaderboard score.

[Watch the fresh-road comparison](fresh-roads.mp4) · [Scores, crashes and first differences](results.json) · [Photographed scorecards](scorecards.png) · [Stock-game and save receipts](stock.json) · [Release checks](qualification.json) · [Workspace build](workspace.json) · [Original games and notebook](https://github.com/lucronn/sdcp/releases/tag/racing-retry-fresh-roads)

### Fresh roads

| Road | Previous best | Retry best | Previous crashes | Retry crashes |
| --- | ---: | ---: | ---: | ---: |
| 974292 | 651 | 651 | 0 | 0 |
| 519697 | 669 | 669 | 0 | 0 |
| 899514 | 684 | 684 | 0 | 0 |
| 652917 | 692 | 692 | 0 | 0 |
| 501688 | 242 | 246 | 2 | 2 |
| 851650 | 690 | 690 | 0 | 0 |
| 899909 | 659 | 659 | 0 | 0 |
| 488032 | 681 | 681 | 0 | 0 |
| 117802 | 559 | 558 | 2 | 2 |
| 682026 | 679 | 679 | 0 | 0 |
| 811591 | 690 | 690 | 0 | 0 |
| 519757 | 350 | 350 | 1 | 1 |
| 940952 | 670 | 670 | 0 | 0 |
| 540526 | 678 | 678 | 0 | 0 |
| 985992 | 686 | 686 | 0 | 0 |
| 695276 | 676 | 676 | 0 | 0 |

### Familiar controls

| Road | Previous best | Retry best | Previous crashes | Retry crashes |
| --- | ---: | ---: | ---: | ---: |
| 669952 | 32 | 657 | 21 | 1 |
| 846395 | 665 | 665 | 0 | 0 |
| 231277 | 374 | 260 | 1 | 2 |
| 518136 | 374 | 371 | 1 | 1 |

## Registered measurements

Draw the first 16 distinct six-digit numbers with Python Random seeded with 202612231914, using randrange(100000, 1000000) and skipping standalone numbers already in versioned racing-health JSON, Python, Markdown or CSV at revision 5486c55a. Alternate which notebook starts on the new roads. Give each driver two game minutes. Record the first pictured result, first change of steering, first different camera frame, number of crashes and highest pictured single-life score on every road. The organiser's raw and saved scores are reported separately.

Require 599 replies and 2,396 camera frames per run, verified by replaying the organizer packets. Keep any incomplete clocks and allow one paired repeat on the same road. The first life must match through the decision displaying the scorecard. On a clean road compare all controls and pictures. Check each new layout has a distinct visible obstacle layout.

Across new roads require at least the selected total of best-life points, no increase in crashes and preservation of every clean finish. Report per-road losses even if the total rises. At least one changed steering request after a crash on a new road is needed to say this group exercised the retry. On the four controls look for more aggregate points and fewer crashes. Before changing the contest download, verify the other public games and the organizer save path.

## Reproduce the comparison

The original downloads include the camera JPEGs, the organizer's input packets, the participant's applied requests, the result cards and the Parquet outputs. The checker verifies archive sizes and hashes, reads the crash cards, compares every first life, and recalculates the stock and save-layout reports. It requires Python 3.12, Pillow, Polars and zstd.

```sh
gh release download racing-retry-fresh-roads --repo lucronn/sdcp --dir /tmp/sdcp-retry-downloads
python verify.py /tmp/sdcp-retry-downloads /tmp/sdcp-retry-verification
```
