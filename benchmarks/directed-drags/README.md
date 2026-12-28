# Let go of the mouse

The previous player saw the ball and the square. It left them exactly where it found them for all 30 seconds.

I added a reader for instructions that name the object and destination by color. It checks two recent pictures, starts one drag and lets the organizer finish moving the pointer. It waits if the positions change, either color is ambiguous, or the same pair is still on the board. The game resets that memory at the next episode.

| Test | Previous notebook | With drag support |
| --- | ---: | ---: |
| Correct first drag on the instruction set | 0/120 | 120/120 |
| Correct first drag on fresh layouts | 0/112 | 112/112 |
| Completed placements in a 30 s browser game | 0/8 | 8/8 |

## What I checked

**Each endpoint.** I combined five pairs of object names and three phrasings with eight pictures covering four screen shapes and both directions. The earlier notebook skipped 1,200 decisions. The new one made exactly one drag per assignment, with zero reversals, and left all 630 decisions with a held button alone. [Assignments](assignments.py) · [Measurements](results.json)

**New pictures.** After freezing the notebook I generated 112 different layouts with one to five decoys, three shapes, random sizes and positions. Every ordered pair of the eight colors appeared twice. In 95% of cases the first decision took at most 11.5 ms on this Mac. The organizer grants a decision every 200 ms. This test checked coordinates, so I also measured releases in a browser. [Generator](transfer.py) · [All 112 layouts and replies](layouts.json)

**Release.** Both versions played the same shuffle with the offline organizer in Chromium. The game lights a lamp for each accepted drop. I checked the initial colors, every intervening receipt, the released pointer, the new lamp and two subsequent pictures of the ball on the destination. All eight lamps lit on the scheduled release frame. The eighth lit at frame 299, **14.95 seconds** into the game. The player waited on all 41 decisions during motion. Each run had 149 decisions, 148 following receipts and zero timeouts. [Exercise](drop.html) · [Recorder and judge](play_drops.py) · [Release frames and checksums](browser.json)

## Other games and Kaggle

The notebook repeated all 96 table choices and 216 prior moves, waited on 22 ambiguous instructions, and hit the same 144 moving targets. All 1,112 installed tests passed. I compared the first 30 seconds of each of the four public games against the scored copy. All 596 decisions and 596 pictures matched. [Game-by-game check](stock.json)

Kaggle completed a private CPU save with internet disabled. The returned notebook matched all 34 cells and 32 Python modules. It built the seven native helpers. My only ranked result at 18:17 UTC on December 28 was **0.164**. First place was **0.588**. The browser exercise is a local test of one skill. It requires a clear gesture instruction, two distinct named colors and stationary, well-separated objects. The frequency of these instructions in hidden games is unknown. [Private save receipt](hosted.json) · [Leaderboard](https://www.kaggle.com/competitions/generalist-gaming-agent/leaderboard) · [Issue 357](https://github.com/lucronn/sdcp/issues/357)

## Reproduction

The candidate SHA-256 is `dc80406f5258e4459cfd81596d437bf0e9db724d894124864bf05bc228174742`. I used Python 3.14.6 and Pillow 12.3.0 for the synthetic trials, Python 3.12.11 with the practice dependencies for headless play, and organizer API 1.3. See the [movement and targeting setup](../unfamiliar-game-coverage/README.md#reproduce-the-trials) for the release, kit, directory layout and practice commands. From this directory use a fresh output path. The builder requires the pinned parent notebook. The referee and exercise run outside the player.

```sh
python3 -B ../unfamiliar-game-coverage/build.py "$SOURCE" "$OUT/parent" combined
python3 -B build_drag.py "$OUT/parent/sdcp-contest.ipynb" "$SOURCE" "$OUT/trial"
python3 -B assignments.py "$OUT/parent" "$KIT" "$OUT/control.json"
python3 -B assignments.py "$OUT/trial" "$KIT" "$OUT/trial.json"
python3 -B transfer.py "$OUT/parent" "$OUT/trial" "$KIT" "$OUT/layouts.json" --seed 2026122807
PYTHONPATH="$OUT/trial/modules:$KIT" python3 -B -m unittest test_drag
python -B play_drops.py play "$RUNS" .. "$OUT/parent/sdcp-contest.ipynb" "$OUT/browser/control"
python -B play_drops.py play "$RUNS" .. "$OUT/trial/sdcp-contest.ipynb" "$OUT/browser/candidate"
python -B play_drops.py compare "$OUT/browser/control" "$OUT/browser/candidate"
```
