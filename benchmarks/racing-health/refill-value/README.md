# Is another refill worth leaving the stripe?

At 24.2 seconds on road E the car had about **77% health**. The frozen refill reader steered left for four frames to collect a real blue square. The revised driver waits on that exact picture with the same keys queued. At 6.2 seconds on road F it sees **42% health** and keeps all four up inputs toward the refill. The native and portable route planners reproduced both decisions. [Both cameras and their controls](detour.json) · [Reproduce the substitutions](replay_detour.py)

The earlier driver prices pickups by the empty space in the health bar. This trial keeps the same value at or below half health. Above half it discounts the value smoothly. A three-quarters-full tank gives another refill half its previous value. All 714 installed tests passed. [Exact change](planner.patch) · [Notebook identities](builds.json) · [Test output](installed-tests.txt)

I replayed the new notebook on all **2,544** requests delivered to the previous reader in five Linux runs. **192 decisions changed**. All 329 decisions where the planner measured half health or less stayed the same. The lowest health reading on a changed decision was about 54%. [Every changed frame](archived-requests.json) · [Replay the same inputs](archived_requests.py)

## Eight Linux courses

Three notebooks each play the same eight courses, including three independently drawn roads. Each worker rotates the order and preserves the first attempts. The additional Mac F run uses both previously archived baseline runs. [Registered criteria](registration.md) · [Linux jobs](https://github.com/lucronn/sdcp/actions/runs/51270832745)

On Mac road F, the revised driver finished without a crash at **658 points**. The refill reader finished at **663 with no crashes**, and the released driver’s best life reached **342** with three crashes. All three received 599 decisions. Across all four of the released driver’s lives its photographed scores sum to 595. [Revised finish photograph](mac-finish.jpg) · [Earlier release and refill-reader records](../pictured-refills/mac-f.json)

Each cell gives the best photographed score in a single life, followed by crashes.

| Course | Released driver | Earlier refill reader | Revised driver |
| --- | ---: | ---: | ---: |
| E | 679 / 0 | 676 / 0 | 691 / 0 |
| F | 575 / 1 | 653 / 0 | 660 / 0 |
| O | 278 / 4 | 588 / 0 | 644 / 0 |
| P | 650 / 0 | 647 / 0 | 665 / 0 |
| Standard | 171 / 0 | 171 / 0 | 168 / 0 |
| Q · new | 658 / 0 | 658 / 0 | 664 / 0 |
| R · new | 661 / 0 | 660 / 0 | 671 / 0 |
| S · new | 79 / 7 | 574 / 1 | 585 / 1 |

The revised racer beat both comparisons on seven courses. Its five familiar courses totaled **2,828 with no crashes**. The earlier reader reached 2,735 with no crashes, and the release reached 2,353 with five. The three previously unseen courses totaled **1,920 with one crash**, versus 1,892 with one for the reader and 1,398 with seven for the release. The standard course cost three points. All 13,026 scheduled decisions arrived. [Individual scores and registered checks](results.json) · [Original crash cards](result-cards.png) · [Scores across all lives](all-lives.json)

At 24.50–24.90 seconds on E, all nine revised camera frames showed the car on the scoring stripe. The earlier reader was off it in all nine. On S the released driver crashed seven times. Its best life scored 79 and its lives added up to 530. The revised driver's best life scored 585 and its two lives added up to 647. The contest organizer saved zero for these practice races. [Original steering and E camera sample](steering.json) · [Mac and Linux comparison](mac-f.json) · [Watch all three drivers](refill-value.mp4#t=0.1)

To rebuild all three notebooks and check each decision, scorecard and comparison from the published files, run `python verify.py /path/to/new-directory` with Python 3.12, the [practice dependencies](../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt), a C compiler, libjpeg and zstd. [Archive identities and download links](archives.json) · [Stock games and save-layout checks](https://github.com/lucronn/sdcp/actions/runs/51272576127)

## Release

I selected this notebook after the three other standard games reproduced all **447 controls and 1,788 camera frames**. The organizer wrote the expected save file with both Kaggle input layouts. The published source package rebuilt the exact raced notebook and passed its 712 included tests. The development checkout passed 714. [Download the notebook and source](https://github.com/lucronn/sdcp/releases/tag/stripe-and-refills) · [Selection, stock scores and both save files](qualification.json) · [Source identity and native helpers](package.json)

The only remaining crash for the revised racer happened at **14.65 seconds** on road S. Its first 73 decision pictures and controls matched the earlier refill reader through that crash. They first steered differently during their second lives. [Last nine decisions before the crash](s-contact.json) · [Stock recordings and save archives](stock-archives.json)

After running `verify.py`, run `python qualification.py /path/to/new-stock-directory /path/to/verified-races/players --download --check` to independently verify the other games and both saves. To reproduce the source package, run `python package.py /path/to/previous-release/practice-source.tar.gz /path/to/verified-races/players/kit /path/to/new-output`. [Previous release](https://github.com/lucronn/sdcp/releases/tag/longer-corridor-first)
