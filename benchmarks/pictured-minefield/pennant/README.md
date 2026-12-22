# The same flag on two computers

On practice board F, the same frozen notebook opened all **80 safe squares on Mac** and reached “YOU WIN!” in **51.7 seconds**. On Linux it stopped at **11**. Both hosts delivered all 299 decisions. No pair of their 1,196 camera frames was byte-identical. Their first different control came at frame 56. [Watch both screens](four-linux-boards.mp4) · [Jump to the Mac win](four-linux-boards.mp4#t=5.2) · [Cross-host comparison](portability.json)

I tested the released notebook and the flag-finishing candidate on four previously unseen Linux boards. Their safe-square counts matched on all four. Neither showed a win. On board I the opening corner was a mine. All eight games delivered 299 decisions, and the independent checker confirmed every post-opening move. Every raw organizer score was empty and every saved score was zero. I kept the earlier public release. [Registered comparison](https://github.com/lucronn/sdcp/issues/105) · [Four live Linux runners](https://github.com/lucronn/sdcp/actions/runs/50942239080) · [Machine-readable results](results.json)

| Board | Release | Candidate | What the camera showed |
| --- | ---: | ---: | --- |
| F | 11 / 80 | 11 / 80 | [One new hint flag](linux/f/trial/finish.jpg) |
| G | 69 / 80 | 69 / 80 | [One new hint flag](linux/g/trial/finish.jpg) |
| H | 1 / 80 | 1 / 80 | [One new hint flag](linux/h/trial/finish.jpg) |
| I | 0 / 80 | 0 / 80 | [Opening loss at 0.7 s](linux/i/trial/finish.jpg) |

On F, G and H the game placed a flag and changed the help counter. The notebook read the new counter, but it missed the new flag. The Linux artwork began five pixels below the top of a 48-pixel square. The reader's inset required six. The Mac flag fit inside the inset. The next test compares a near-edge marker with the pennant on the game's own button. [Linux and Mac on F](linux/f/) · [Mac F original picture](mac/f/trial/finish.jpg) · [Flag reader](minefield.py) · [Follow-up study](https://github.com/lucronn/sdcp/issues/106)

The original Mac calibration board produced a win at 46.9 seconds. The new reader identified its raised, pressed, reset, missing and duplicated controls in 20 checks at four positions or scales when given the correct grid. The existing grid finder found eight of ten columns on both rescaled pictures. The live comparison used the original 900 × 760 viewport. [Calibration record](calibration/score.json) · [Transformed-picture checks](controls.py) · [518 source tests](source-suite.txt)

Each Linux folder holds the runner details and both first attempts. Each game contains its original organizer score, actions, timestamped camera packets and game images in the archive. The separately registered Mac F repeat used the same seed and notebook. [Linux archives and checksums](linux/) · [Mac repeat](mac/f/trial/) · [Frozen files](frozen.json) · [Separate Mac registration](https://github.com/lucronn/sdcp/issues/105#issuecomment-7932733485)

## Reproduce

With the [picture-checking dependencies](../visible-help/README.md#reproduce-it), Python 3.12 and FFmpeg, run these from this directory.

```sh
python rebuild.py
python controls.py
python measure.py calibration
python measure.py
python portability.py
python film.py --check
```

The scoreboard checker labels the original Linux flag and loss message separately from the player. It verifies the hashes of those photographs, reads the game receipts, and checks each post-opening move against the visible clues. The film verifier compares 32 encoded camera regions with their original images. [Visual witnesses](readings.json) · [Game checker](measure.py) · [Film checker](film.py)
