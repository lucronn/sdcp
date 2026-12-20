# How long until the game confirms the first move?

The installed notebook took a median **17.63 seconds on Mac** and **19.76 seconds on the VPS** from starting the practice command to the racing game acknowledging Space. I tried starting the notebook and importing the gateway at the same time. That saved **0.62 and 0.49 seconds** respectively. I kept the installed launchers because the savings fell below the 10% target on both hosts. [Protocol posted before play](https://github.com/lucronn/sdcp/issues/22#issuecomment-7881129489) · [Verified results](results.json)

| Four pairs per host | Installed | Overlapped imports | Pairs won by the trial |
| --- | ---: | ---: | ---: |
| Mac, launch to confirmed Space | 17.63 s | 17.01 s | 4 of 4 |
| VPS, launch to confirmed Space | 19.76 s | 19.27 s | 3 of 4 |

![Time to the first confirmed Space input in each pair of races](paired-launches.png)

All 16 six-second races scored 32 points and delivered every scheduled decision, **464 of 464** in total. Both launchers used the same selected notebook, July 23 seed and organizer. Within each host each pair opened on the same JPEG and issued the same Space input. Both host project suites also passed against both launcher versions, 361 tests on Mac and 301 on Linux. [Mac games and launch receipts](mac/) · [VPS games and launch receipts](linux/)

## Where the time went

I timed one more race on each host using the installed launcher with clocks around the organizer's existing browser methods. Before the episode begins, the organizer asks the browser to run 300 virtual frames. The frame counter advanced by exactly 300 on each call. That call took **14.98 of 17.41 seconds** from launch to the first confirmed input on Mac and **15.12 of 19.36 seconds** on the VPS. The player had yet to receive its first picture. Both diagnostic games also scored 32 and delivered all 29 turns. [Mac diagnostic game](mac/diagnostic.tar.xz) · [VPS diagnostic game](linux/diagnostic.tar.xz) · [Boundary clocks](hold_clock.py)

## Reproduce the measurement

The outer monotonic clock starts just before spawning the normal practice command. The end timestamp comes from the first subsequent gateway observation that carries a successful receipt for the opening action. The verifier matches the clock implementation and session, the actual Space input, its receipt, and the original game records. The organizers on both systems matched on all 62 bundled assets. [Verifier](check.py) · [Mac organizer identity](mac/installed.json) · [Linux organizer identity](linux/installed.json)

From this directory, run `python check.py` with Python 3.12+, Pillow, NumPy and Polars. Compare its output with `results.json`. Run `python -m unittest discover -s . -p 'test_*.py'` to check rejection of mismatched clocks and sessions. `python plot.py` redraws the figure with Matplotlib. To run fresh games, `prepare.py` stages the two host-specific launchers, `play.py` runs the eight ordinary races per host and `diagnose.py` times one separate browser startup. [Trial order and thresholds](protocol.md)
