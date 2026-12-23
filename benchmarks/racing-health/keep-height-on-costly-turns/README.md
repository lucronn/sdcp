# Keep height on costly clear turns

The stripe driver took one wider turn at 4.80 seconds and finished a road it had crashed on 21 times. On a second road, borrowing the wider turn at 87.00 caused the crash. The first turn added an up press. The second added a down press. Across 52 distinct earlier pictures, only four wider escapes that cost scoring time added net downward steering. [Two live exchanges and the recorded keys](../rejoined-turn-exchange)

This candidate keeps the previous collision and scoring checks. When giving up scoring time to clear a sustained brush, it takes the wider path only if its down presses minus its up presses do not exceed the ordinary path's. The participant uses the visible road and its queued steering. [Participant patch](planner.patch)

On the two old histories it chose the wider turn at 4.80 and the stripe turn at 87.00. At 87.20 it chose different replies on the two histories, consistent with the different keys already queued. Its packaged notebook rebuilt exactly, loaded all six native helpers and passed 767 tests. It also reproduced all 746 archived moves on three stock game openings and Hextris. [Other games](other-games.json) · [Measured replies](camera-choices.json) · [Package](package.json) · [Source and notebook identities](builds.json)

## Measured results

The new driver took the wide turn on the road that used to cost 21 lives. It scored **691** and finished cleanly. It also finished the second problem road with **676 points**, up from 610 and a crash on the previous trial. Across four familiar roads, the current contest driver crashed **22 times**. This one crashed **once**.

Eight new roads gave a closer result. On one, the current driver crashed and its best life scored **374**. The trial finished with **677**. On another, the current driver finished with **665** while the trial crashed and its best life scored **341**. It ended five points behind overall, **5,126 to 5,131**, with one crash apiece. I kept the current contest download. [24-second comparison](heights.mp4)

All 24 two-minute Ubuntu games delivered every scheduled reply. Each notebook played 7,188 decisions over 28,752 frames. The complete applied controls and photographed scores reproduced from the archived games. The public kit supplied no raw contest score and saved zero. Each cell below gives the best pictured score in one life and total crashes. [Familiar scorecards](primary-cards.png) · [New road scorecards](unseen-cards.png) · [Every camera and the experimental notebook](https://github.com/lucronn/sdcp/releases/tag/racing-costly-turn-height-trials)

### Four familiar roads

| Road | Current driver | New rule |
| --- | ---: | ---: |
| 669952 | 32 / 21 | 691 / 0 |
| 629503 | 661 / 0 | 665 / 0 |
| 724794 | 671 / 0 | 676 / 0 |
| 518136 | 374 / 1 | 393 / 1 |

### Eight new roads

| Road | Current driver | New rule |
| --- | ---: | ---: |
| 231277 | 374 / 1 | 677 / 0 |
| 386028 | 692 / 0 | 692 / 0 |
| 832542 | 678 / 0 | 678 / 0 |
| 399274 | 693 / 0 | 698 / 0 |
| 240014 | 678 / 0 | 680 / 0 |
| 752980 | 652 / 0 | 670 / 0 |
| 846395 | 665 / 0 | 341 / 1 |
| 603310 | 699 / 0 | 690 / 0 |

## Registered comparison

Give the selected contest notebook and the candidate two minutes each on four familiar roads and eight previously unopened roads. Alternate which notebook starts. Draw new road numbers with Python Random seeded with 202612231740, skipping numbers already in a published racing course list and any duplicates. The first eight draws were already registered. [Twelve courses](courses.json)

Require all 599 decisions and 2,396 frames, matched opening layout, pictured scores and original organizer receipts. Preserve the originals and allow one paired repeat for any clock miss. To advance, require clean finishes on all four familiar courses with no lower best life than the selected notebook on any. On the fresh roads require at least as many total best-life points, no added crashes and no clean finish lost. Later qualification covers the remaining familiar roads, other games and the stock organizer.
