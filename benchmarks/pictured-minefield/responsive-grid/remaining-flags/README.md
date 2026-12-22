# Checking the flag count before the final click

On the 413-pixel Linux board, the previous notebook opened every safe square and then clicked a mine at 27.1 seconds. The new player noticed the disagreement sooner. It had 22 unmarked squares and 20 flags left. Its local clues called three squares safe. At most two could be.

The player marked the 18 mines supported by full neighboring clues and asked the game for two hints. The second hint marked the bottom-right corner, the exact square that ended the previous game. **YOU WIN!** appeared at **48.3 seconds** with 20 visible flags. It opened the last two safe squares at 48.9 and 49.5 seconds. Both notebooks received all 299 decisions and drew 1,200 frames, starting from the same JPEG. [Watch the 17.2-second comparison](flagging-the-last-corner.mp4) · [Original win picture](calibration/win.jpg) · [Counts, controls and game clocks](calibration/results.json) · [Final actions and their pictured results](calibration/last-moves.json)

The first counter-only replay stopped before the loss. The first live repair repeated all 299 released actions on Linux and hit the mine again. The counter had read 20 on the Mac and abstained on the native runner. The fixed notebook carries its own small alphabet drawn from DejaVu Sans Mono. On the same Linux opening, the old counter returned unknown and the bundled one returned 20. [First counter-only replay](counter-only-replay.json) · [First Linux attempt](first-linux/) · [Native counter readings](calibration/native-counter-readings.json) · [Font subset recipe](subset_counter_font.py) · [Versioned reference font](https://github.com/matplotlib/matplotlib/blob/v3.10.8/lib/matplotlib/mpl-data/fonts/ttf/DejaVuSansMono.ttf)

The external heading checker initially reported an unrecognized print at 48.3 seconds. The original JPEG clearly reads “YOU WIN!”. Its digest and transcription are an additional reference for the external checker. The participant receives only the organizer's ordinary pictures, rules and input receipts. The practice gateway supplied no numeric score for this game. [Original checker output](calibration/original-heading-result.json) · [Transcribed photograph](calibration/witness.json) · [Trial frozen before the two fresh boards](https://github.com/lucronn/sdcp/issues/141#issuecomment-7962791038)

## All five Ubuntu games

Each pair played for 60 game seconds and began with identical pixels. The 375- and 900-pixel games share a layout. The other three use distinct layouts. Times below are when the pictured win or loss first appeared. Safe counts stop before a losing board reveals its mines. [Complete measurements](results.json) · [Release decision and native run links](selection.json)

| Screen width | Released player | Experimental player | Safe squares, old → new | Final flags, old → new |
| --- | --- | --- | --- | --- |
| 375 px | Won at 51.7 s | Won at 51.7 s | 80 → 80 | 20 → 20 |
| 413 px | Lost at 27.1 s | Won at 48.3 s | 80 → 80 | 0 → 20 |
| 900 px | Won at 51.7 s | Won at 51.9 s | 80 → 80 | 20 → 20 |
| 401 px, fresh | Lost at 0.7 s | Lost at 0.7 s | 0 → 0 | 0 → 0 |
| 427 px, fresh | Lost at 19.9 s | Won at 42.3 s | 80 → 80 | 0 → 20 |

On the fresh 427-pixel board, the new player placed 19 flags from the screen and received one through a hint. On the 401-pixel board both players chose the same first square. The external checker initially missed the printed loss. The two final JPEGs have identical bytes and read “BOOM! Game Over!”. [Fresh win](fresh/win.jpg) · [Shared loss](fresh/first-click-loss.jpg) · [First checker output](fresh/original-heading-result.json) · [Heading transcription](fresh/witness.json)

Every game drew all 1,200 frames. Nine of the ten players received all 299 scheduled turns. The wide experimental run received 298. Its frame-12 reply took 157.604 milliseconds at the relay and the next request arrived at frame 20. The released notebook stays selected. [Wide game](https://github.com/lucronn/sdcp/actions/runs/51135648722) · [Current notebook](https://github.com/lucronn/sdcp/releases/tag/responsive-minefield)

The experimental notebook passed **613 source tests**, both Kaggle save layouts and all four short stock games. All 596 controls and their pictures matched the selected release. I rebuilt the notebook from the public download and reproduced the five paired results byte for byte. [Compatibility](compatibility.json) · [Reproduction](reproduction.json) · [Download the notebook and original runs](https://github.com/lucronn/sdcp/releases/tag/pictured-flag-balance-evidence)
