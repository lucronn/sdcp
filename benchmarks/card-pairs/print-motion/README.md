# Recognizing a pair while the cards are moving

The old grader missed two pairs in the revised player's second shuffle. Both trains were visible. The card on the right was still straightening up. The new grader allows white ink to shift by up to two source pixels in either direction, checks that the whole printed shape still agrees, and then waits for both cards to leave. [Watch both shuffles](fresh-shuffles.mp4) · [Jump to the matching trains](fresh-shuffles.mp4#t=19.35)

On two fresh shuffles the remembered-card notebook flipped the same squares in the same order as the released notebook. It got back to the deck chooser **1.4 seconds earlier on each**. Both players cleared all five pairs both times. The independent photo review marked 20 matches and 10 different pairs across the four games. The old grader credited 17 matches. The new grader agreed on all 30 attempts. [Labels recorded before scoring](https://github.com/lucronn/sdcp/issues/101#issuecomment-7929672310) · [Recomputed scorecards and original photo IDs](results.json)

| Game | Board clicks | Earlier grader | New grader | Back at chooser | Every attempted pair |
| --- | ---: | ---: | ---: | ---: | --- |
| parent-e | 16 | 5/5 | 5/5 | 44.1 s | [parent-e pictures](parent-e/attempts.png) |
| trial-e | 16 | 5/5 | 5/5 | 42.7 s | [trial-e pictures](trial-e/attempts.png) |
| parent-f | 14 | 4/5 | 5/5 | 37.9 s | [parent-f pictures](parent-f/attempts.png) |
| trial-f | 14 | 3/5 | 5/5 | 36.5 s | [trial-f pictures](trial-f/attempts.png) |

Each contact sheet shows both chosen squares at five fixed times after the second click. For all 20 matches, two consecutive original JPEGs also show both entire 120 × 120 squares empty. The two practice notebooks delivered all 1,196 scheduled replies, with no drops or errors. The organizer recorded zero in each score row and supplied no raw game score. The match counts and finish times come from these pictures. [Original E capture](parent-e/capture.tar.gz) · [E trial pictures](trial-e/capture.tar.gz) · [Original F capture](parent-f/capture.tar.gz) · [F trial pictures](trial-f/capture.tar.gz) · [Launch order and notebook identities](launches.json)

I made the revised notebook the public download after it reproduced all 596 controls and pictures across the four standard 30-second games. The clean source, packaged source and installed copy each passed 506 tests. [Download the notebook](https://github.com/lucronn/sdcp/releases/download/moving-card-prints/sdcp-contest.ipynb) · [Four-game comparison](stock.json) · [Selection receipt](selection.json)

## Why the grader changed

In the earlier study it had missed two pairs of buses, two ambulances and two trains. The new comparison recovered those four Mac pairs and the previously documented Debian bus pair. In 80 comparisons I gave different prints the same paper color. They were all rejected, and the same treatment preserved all ten true comparisons. Another 80 different-print and 40 covered or empty comparisons were also rejected. I froze the grader before playing either fresh shuffle. The earlier release and Linux reports keep their recorded outcomes. [Five calibration misses and controls](controls.json) · [See the original four Mac misses](../first-reveal/known-choice/uncredited-prints.png) · [Original Linux game](../linux-release/) · [Frozen code](frozen.json) · [Registered criteria](https://github.com/lucronn/sdcp/issues/101)

## Reproduce

With Python 3.12 or newer, NumPy, Pillow, Polars, FFmpeg and ffprobe, run these commands from this directory.

```sh
python check_controls.py
python review_pictures.py
python verify_games.py
python movie.py
python verify_selection.py
```

The trial archives reuse identical JPEGs from the released game of the same shuffle. Reconstruction checks every original image digest. The film checker compares sampled source pictures at both panel positions and verifies the encoded game clock. [Notebook source and build](../first-reveal/known-choice/rebuild_guard.py) · [Practice fixture](../deck-choice/fixture.json) · [Live organizer runner](../../unfamiliar-paddle/play.py) · [Dates, salts and run order](registration.md)
