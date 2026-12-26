# What one more pickup cost

At 78.2 seconds both players were beside the stairs with 31 charge. The selected player went down. The trial went left after a flower. It reached the flower’s old square four moves later. The counter finally went up at 83.4 seconds. The detour brought one more nutrient onto floor 4 and left the trial with **25 charge**, down from **30**. [Watch both players](https://lucronn.github.io/sdcp/#replay-bc4700e0adcee96b)

The trial changes when the player takes the stairs. If it has learned that the next floor needs more charge, it can take up to five steps toward a visible nutrient before going downstairs. It rechecks the picture after each move and budgets enough charge to walk back even if the flower gets away. [Notebook change](approach.patch) · [Five regression cases](test_short_crossing.py) · [Registered criteria](registration.md)

| Host and game clock | Peak score, selected → trial | Highest floor | Charge entering floor 4 on the changed attempt | Nutrients entering floor 4 |
| --- | ---: | ---: | ---: | ---: |
| [Mac · 100 s](mac-diagnostic.json) | 24 → 36 | 4 → 4 | 30 → 25 | 6 → 7 |
| [Ubuntu · 240 s](ubuntu-diagnostic.json) | 32 → 36 | 4 → 4 | 30 → 25 | 6 → 7 |

Over four minutes on Ubuntu the best score rose from **32 to 36**. Both players stopped on floor 4. All four trial attempts that reached floor 4 ran out of charge there. [Every fourth-floor visit](floor-four-visits.json)

The selected notebook used one arrow to reach the next floor. The trial used 17. Its charge fell by one on 16 turns and rose by ten on the pickup. All **3,396 decisions** replayed from their original JPEGs and every following input receipt matched the preceding action. The trial made five moves under the new rule on the first changed Mac attempt. A later move collected the nutrient. The selected player entered floor 4 at 78.6 seconds, and the trial at 85.0. Both notebooks used the organizer’s game pictures and input receipts. The original Ubuntu control came from the November 20 game published in the preceding study. The primary runner rebuilt the control, replayed its original camera and matched its original audit. It then ran the frozen trial for four minutes. [Compared packages and operations](runs.json)

The diagnostic required an extra pickup and more charge at the crossing, plus floor 5 and more than 32 points on Ubuntu. I kept the selected notebook and left the three qualification boards unopened. [Release decision](selection.json) · [Checks](results.json)

## Reproduce either pair

The ordinary restore command selects the verified compact camera download for the measured pairs. Add `--index` with this study’s `archives.json` to choose the original full-file release. [Camera sizes and restore checks](https://github.com/lucronn/sdcp/tree/main/benchmarks/maze-flower-approach/shared-arrow/ten-minutes/seek/paired/)

Use Python 3.12, GitHub CLI, Zstandard, a C compiler and libjpeg. From the publishing checkout run the commands below. Pass `ubuntu` in place of `mac` and a fresh work directory to reproduce the four-minute pair.

```sh
python3 -m pip install -r benchmarks/submission-output/public-roster/owned-reader/arm-linux/requirements.txt
python3 benchmarks/maze-reserves/short-crossing/restore.py mac diagnostic /tmp/pickup-assets /tmp/pickup-mac
python3 benchmarks/maze-reserves/short-crossing/qualify.py
python3 benchmarks/maze-reserves/short-crossing/film.py /tmp/pickup-mac benchmarks/maze-reserves/short-crossing/results.json /tmp/one-more-pickup.mp4
```

[Camera and receipt downloads](https://github.com/lucronn/sdcp/releases/tag/maze-short-crossing-trial) · [Original Ubuntu control](https://github.com/lucronn/sdcp/releases/tag/maze-repeated-walk-trial) · [Asset sizes and SHA-256](archives.json) · [Original Ubuntu game](https://github.com/lucronn/sdcp/actions/runs/51951976113) · [Issue 266](https://github.com/lucronn/sdcp/issues/266)
