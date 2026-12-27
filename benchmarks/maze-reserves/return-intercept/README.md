# The last flower

It took 17 moves to catch a flower. Then I watched the player do it again.

I gave SDCP a short memory of the chase. On the next try, the flower and player were in the same places two turns in a row. SDCP checked where the flower had gone last time, turned left and caught it in **four moves**.

[Watch the 34-second comparison](../../../media/practice-demos/maze-return-intercept/the-last-flower.mp4) · [Measurements](results.json) · [Original plan](protocol.md) · [Issue 319](https://github.com/lucronn/sdcp/issues/319)

## How that changed the score

On the November 28 practice board the score is floor × nutrients. Both players collected nine nutrients. The original player ran out of charge on floor four. The trial had just enough to reach floor five. **36 became 45.** I ran the same trial on Mac and Ubuntu.

| Fourth attempt | Current player on Ubuntu | Trial on Mac | Trial on Ubuntu |
| --- | ---: | ---: | ---: |
| Time to catch the flower | 6.8 s | 1.6 s | 1.6 s |
| Charge at the catch | 33 | 46 | 46 |
| Floor two | 25 at 192.6 s | 37 at 187.8 s | 37 at 187.8 s |
| Floor three | 36 at 201.8 s | 43 at 197.0 s | 43 at 197.0 s |
| Floor four | 22 at 217.4 s | 27 at 212.6 s | 27 at 212.6 s |
| Best score in four minutes | 36 at 230.6 s | 45 at 231.4 s | 45 at 231.4 s |

The catch saved 13 moves. It also left me one tile farther from the stairs. That explains the **12 extra charge and 4.8 seconds** I gained by floor two. I used the last unit of charge entering floor five. It counted.

## What the player remembered

The player keeps up to 24 steps of a chase on the first floor. It saves the chase when the nutrient and charge counters confirm the catch. After a restart on the same layout, two matching positions, flowers, charge readings and supply layouts can start a shorter approach. It checks for a clear path and enough time to reach the stairs. It sends one arrow, waits for the next picture and abandons the approach if the flower turns away. [Code](intercept.patch) · [Tests](test_return_intercept.py)

I compared the [selected notebook](../../ring-stacking/brief/selection.json) with the [installed trial](package.json). Both Ubuntu cameras showed the same first 914 images. The first 912 replies matched. At 182.6 seconds the current player went up and the new player went left. The shortcut guided three moves. It changed the ordinary choice twice, then both policies wanted left. The existing harvest rule took the flower on the fourth move. [First change](prefix.json) · [Mac trace](mac-trace.json) · [Ubuntu trace](ubuntu-trace.json)

Each host verified the 102 kit files, passed all 1,039 installed tests and reproduced every reply from its first four-minute recording. The two trial runs agreed on 1,199 decisions, visible counters and decoded boards despite different JPEG bytes. Each had 1,198 following acknowledgments. [Ubuntu run](https://github.com/lucronn/sdcp/actions/runs/52101772924) · [Scoring code](chase_results.py)

## Other boards and games

I replayed this notebook against five other maze recordings from the selected player. All **5,995 decisions** matched. The shortcut never fired on those five boards. [Board results](other-mazes.json) · [Replay code](other_mazes.py)

I checked **19,904** further recorded decisions against the selected player’s request and action hashes. That includes [15,442 racing and starter decisions](../../racing-health/visible-bottom/replay_release.py), [3,338 ring and mixed decisions](../../ring-stacking/brief/replay.py) and [1,124 setup examples](../nearby-exit/instructions.py). [Counts and hashes](controls.json)

I also ran all four public games on the Mac for 30 seconds each, with the selected download’s date and seeds. My first run stopped during Cavebots when the Mac ran out of disk space. I kept the failure log and reran the entire check after freeing space. All **596 images and 596 commands** matched the selected player, with zero input timeouts. [Results](mac-stock-results.json) · [Archive](mac-stock-archive.json) · [Selected run](../../ring-stacking/brief/mac-archive.json)

I tried the shortcut on [four new boards](fresh-boards.md). All four tied. The two players sent the same 4,796 commands, so I kept the current contest notebook. [Scores and replays](series-results.json) · [Issue 320](https://github.com/lucronn/sdcp/issues/320)

## Reproduce it

Use Python 3.12 with the [organizer environment](../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt), GitHub CLI, Git, C and C++ compilers, libjpeg, Zstandard and FFmpeg. Run from this directory with the [selected source](https://github.com/lucronn/sdcp/releases/tag/ring-setup-instructions) saved as `practice-source.tar.gz` and the extracted organizer kit under `kit/`.

```sh
python -B build.py practice-source.tar.gz kit trial
python -B repeat.py selected trial/installed kit selected > first.json
diff -u prefix.json first.json
python -B repeat.py mac trial/installed kit macassets > mac.json
diff -u mac-trace.json mac.json
python -B repeat.py ubuntu trial/installed kit ubuntuassets > ubuntu.json
diff -u ubuntu-trace.json ubuntu.json
python -B chase_results.py selected macassets ubuntuassets > measured.json
diff -u results.json measured.json
python -B other_mazes.py trial/installed kit previous > other.json
diff -u other-mazes.json other.json
python -B ../flower-return/mac_stock.py --study . stock-cache > games.json
diff -u mac-stock-results.json games.json
python -B show_chase.py selected ubuntuassets the-last-flower.mp4 > rendered.json
```

The [replay](repeat.py) checks file sizes and hashes, then decodes one block at a time. It reads an existing local camera when available. The [film](show_chase.py) uses Ubuntu screenshots enlarged around the player. The opening dots show the flower’s actual earlier positions. The race pauses each side at the catch and compares the next floors on arrival. [Frame hashes](film.json) · [Recording index](archives.json) · [Practice source, notebook and recordings](https://github.com/lucronn/sdcp/releases/tag/maze-return-intercept)
