# Walking past a pictured battery

The released player collected a battery, then waited for its next picture before asking to move right. The trial checked the pictured walls and the accepted first arrow. It sent Right on the earlier turn and checked the pickup, health counter and next square on later frames. A second trial handed control back to the existing walker as soon as the battery was visibly spent.

On the July 23 practice layout, all three players saw the battery disappear under the player at **3.85 seconds**. Each column below gives the first game picture with an unambiguous player on that square. The original pictures arrive every 50 ms. The organizer asks the player for a decision every 200 ms.

| Pictured position | Released player | First trial | Revised trial |
| --- | ---: | ---: | ---: |
| First square after battery | 4.30 s | 4.10 s | 4.10 s |
| Second | 4.50 s | 4.50 s | 4.30 s |
| Third | 4.70 s | 4.70 s | 4.50 s |
| Fourth | 4.90 s | 4.90 s | 4.70 s |
| Fifth | 5.10 s | 5.10 s | 4.90 s |
| First picture of floor two | 11.05 s | 11.05 s | 10.85 s |
| Best displayed score after 30 seconds | 20 | 20 | 20 |

All 19 decision pictures through the first different action were byte-identical across the July runs. The revised player reached floors three and four 0.20 s earlier as well. The local gateway withholds the contest score. All scores here come from the displayed game counters. [Watch 18 seconds](../../media/practice-demos/refill-continuation/one-move.mp4) · [Original frame readings and native outcomes](results.json) · [Study registration](https://github.com/lucronn/sdcp/issues/196)

## Other layouts

In two independent April 17 games at 105 game seconds, the released player and first trial reached 224, with all 524 decisions and pictures matching. September 18 at 90 seconds finished at 150 for both, with all 449 decisions and pictures matching. Each completed all scheduled turns with zero dropped or refused inputs and zero agent errors. The revised trial also reproduced both released recordings through their last reply. The separate default-date 75-second input recording replayed all 374 released replies in the first trial. The score criterion for installing the trial was unmet. [Normal notebook replays](replays.json)

## Reproduce it

Use the [original participant source](https://github.com/lucronn/sdcp/releases/download/pictured-disc-opening/practice-source.tar.gz). Apply [the first change](player.patch) to the extracted source with `patch -p1`, copy [its tests](test_refill_continuation.py) into `tests/`, then run `python build_submission.py candidate.ipynb`. For the revision, additionally apply [the handoff change](handoff.patch) and [its test change](handoff-test.patch) and build again. The patches rebuilt both played notebooks byte for byte. The first and second suites passed 795 and 796 tests. The exact notebooks and all four camera archives are available in the [research release](https://github.com/lucronn/sdcp/releases/tag/verified-refill-walk). [Build identities](builds.json) · [Original design](registration.md) · [Second trial registered after the first comparison](handoff.md)

Extract the four request archives into one directory. The verifier uses the organizer SDK, Pillow, and the [recording tools](../submission-output/recorded-requests/). Put the practice sources and the official SDK on the Python path. Recreate the default control report with `practice_replay.py stock-opening candidate.ipynb stock-check --official SDK` inside the runs directory. Run `python verify.py RUNS results.json --pictures pictures` to check the recorded requests and read every camera frame around the July pickup. Run `python film.py pictures results.json one-move.mp4` to rebuild the film.
