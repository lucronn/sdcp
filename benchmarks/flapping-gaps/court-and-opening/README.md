# Flying through pipe gaps

The previous contest notebook scored zero in nine 30-second matches. The revised player cleared at least three gates in one life on **seven of nine**. All four matches on the independently authored, unmodified game reached three. Its final matched replay shows the bird start, flap 17 times and score at **13.85, 19.85 and 25.85 seconds**. [Watch both original cameras](../../../media/practice-demos/flapping-gaps/independent-court.mp4) · [Every score change, input count and camera digest](results.json)

| Game and seed set | Viewport | Previous | Revised |
| --- | --- | ---: | ---: |
| Repaired game, development | 800 × 600 | 0 | 4 |
| Repaired game, new viewport | 900 × 680 | 0 | 4 |
| Repaired game, February 21 | 880 × 660 | 0 | 4 |
| Repaired game, March 5 | 840 × 620 | 0 | 0 |
| Repaired game, March 11 | 860 × 640 | 0 | 1 |
| Independent original, February 15 | 800 × 600 | 0 | 3 |
| Independent original, February 24 | 880 × 660 | 0 | 3 |
| Independent original, March 2 | 840 × 620 | 0 | 3 |
| Independent original, March 14 | 860 × 640 | 0 | 3 |

The final two unused seeds were the March 11 and March 14 matches. Previous runs informed development on the other seven. Scores are the games' own visible counters. The organizer returned 149 decisions and 596 camera frames per side on all nine pairs. Each original request and preceding input receipt was reconstructed. The scoreboard readers recognized all 10,728 frames. [Registered dates and thresholds](registration.md) · [Scorer](scores.py) · [Original game and one-line restart repair](../)

## What changed

The player finds the sky's lower edge, the bird and both sides of the next pipe opening in the camera. It estimates the bird's fall between pictures and can schedule a flap between two decision times. A visible pair of pipe rims rules out the pipe itself as the bird. Once a gate appears, a momentary loss of the bird cannot trigger another start command. The documented flap key starts play from the independent game’s animated opening panel. [Participant implementation](flap_flight.py) · [Before the pipe and opening corrections](pilot-results.json) · [Intermediate retest](pipe-exclusion-results.json)

Both remaining misses touched the upper pipe. The March 5 game stopped at eight seconds with a score of zero. The March 11 game reached one point before stopping at 13.85 seconds. These local practice scores are from the experimental release. [Trial notebook, source and camera archive](https://github.com/lucronn/sdcp/releases/tag/pictured-flight-courts) · [Issue 290](https://github.com/lucronn/sdcp/issues/290)

## Checks on Ubuntu and Kaggle

A fresh Ubuntu runner rebuilt the exact notebook, passed all 958 installed tests and played the unmodified March 14 game. Its earlier flight notebook scored zero. The revised player scored at frames **277, 397 and 517**, the same three frames as on Mac. Both Linux games returned all 149 decisions. [Native run](https://github.com/lucronn/sdcp/actions/runs/52012877872) · [Linux camera scores](ubuntu.json)

The notebook downloaded from Kaggle matched the previous Kaggle download on **596 of 596 camera pictures and controls** across the four contest starter openings. The private build used the competition's ordinary save path. [Per-game starter comparison](kaggle/starters.json) · [Registered practice outcomes](qualification.json)

The public tracker served the recorded MP4 byte for byte. Chrome opened the replay at four seconds and played it at both 390 and 1440 pixels wide. [Play the comparison](https://lucronn.github.io/sdcp/#replay-2fad52485c477402) · [Playback verification](pages.json)

## Reproduction

Rebuild from the first [flapping trial's source archive](https://github.com/lucronn/sdcp/releases/tag/flapping-gap-trial) with `python build.py PARENT_ARCHIVE ORGANIZER_KIT OUTPUT`. The frozen package passed **958** installed tests with seven native helpers. Kaggle completed an internet-disabled private save containing all 28 cells and all seven helpers. [Package hashes](package.json) · [Kaggle verification](kaggle/hosted.json)

Extract `flight-cameras.tar.gz` from the release into a fresh directory. Run `python scores.py EXTRACTED ORGANIZER_KIT final-roles.json recount.json` and compare that file to `results.json`. To rebuild the film from those cameras, run `python film.py EXTRACTED recount.json last-independent output.mp4`. Scoring uses independently labelled printed digits from the pilot recording. The participant never receives templates from the score readers. [Independent-game scoring](independent_score.py) · [Source recordings and hashes](archives.json)
