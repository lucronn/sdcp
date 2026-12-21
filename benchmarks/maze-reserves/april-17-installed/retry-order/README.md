# Reaching 352 maze points 108 seconds sooner

After three attempts, I let the maze player reuse its best chase setting and try a different route through the batteries. It reached **352 points at 7:56.2** on its fourth attempt. The installed player took five attempts and reached 352 at **9:44.4**. Neither beat that score in ten minutes, so I kept the installed player. Each answered all 2,999 turns. [Watch the 18-second comparison](retry-comparison.mp4) · [Verified scorecards](april.json) · [Criteria posted before playing](https://github.com/lucronn/sdcp/issues/33#issuecomment-7897316013)

Both notebooks received identical game pictures and issued identical controls on the first 1,724 turns. At 5:45, on the first floor of attempt four, the installed player pressed right and the trial pressed up on the same original picture. The replay shows that picture, then the saved game pictures and the best score at each point on the game clock. The last panels use the two original peak images.

| Attempt | Installed start (s) | Installed route | Peak | Trial start (s) | Trial route | Peak |
| ---: | ---: | --- | ---: | ---: | --- | ---: |
| 1 | 3.2 | Battery-aware 5/10 | 224 | 3.2 | Battery-aware 5/10 | 224 |
| 2 | 105.8 | Plain 7/7 | 126 | 105.8 | Plain 7/7 | 126 |
| 3 | 202.2 | Plain 5/4 | 315 | 202.2 | Plain 5/4 | 315 |
| 4 | 344.2 | Plain 9/8 | 140 | 344.2 | Battery-aware 5/4 | 352 |
| 5 | 440.6 | Plain 5/10 | 352 | 480.0 | Plain 9/8 | 140 |
| 6 | 588.2 | Plain 11/4 | 2 | 576.4 | Plain 5/10 | 12 |

Of the 108.2 seconds saved, 96.4 came from starting the successful attempt earlier. The rest came during that attempt. The trial reached 352 in 132.0 seconds from the restart, compared with 143.8 for the installed player.

The two numbers after each route are its starting chase settings. The trial picks the untested battery-aware counterpart only when the newly finished plain route beats every previous plain and charged score, at least two plain settings have finished, and earlier depletion has taught it a reserve on this layout. A different opening clears the history. The player receives only the normal game pictures and control receipts. The observer that checked the scores is separate from the contestant. These are pictured scores in local organizer practice on Mac. The organizer withheld raw scores.

Both native builds produced the same notebook and passed 410 tests each. On three other archived layouts, June 19, December 11 and December 21, both notebooks reproduced all 2,999 controls and the same three choices at restart on each. These runs replayed saved visual observations. [Other-layout replays](other-layouts.json) · [Mac tests](mac-suite.txt) · [Linux tests](linux-suite.txt) · [Frozen notebook](candidate.ipynb) · [Source change](candidate.patch)

## Reproduce

Use Python 3.11 or later with NumPy, Pillow and Polars from this directory. The verifier rebuilds the changed notebook cell, tests the retry rule, reads the peak and restart pictures, checks every control against its ledger, and checks the first different input on a shared game image.

```sh
python verify.py april --check
python movie.py /tmp/retry-comparison.mp4
```

With the organizer's public Python kit, a native compiler, and the original input archives in this checkout, run `python optical.py /path/to/organizer candidate trial` to replay the new run. Use `april`, `june`, `december11` or `december21` for the earlier recordings. Video rendering needs FFmpeg. [New organizer run](2026-04-17-candidate.tar.xz) · [Installed April run](../) · [Prefix and retry choices](optical-replays.json)
