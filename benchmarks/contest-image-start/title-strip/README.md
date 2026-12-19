# Read the racing title before measuring the road

The installed Off Line player builds seven full color masks before it decides whether to press Space. The title test counts blue lettering in a 196 × 42 strip of the 256 × 256 road picture. The trial checks the same strip first when it has no car location. It returns the same Space action and clears the same race state. On an ordinary road it measures the car, line and obstacles as before. [Contestant change](title-strip.patch)

Both notebooks receive the ordinary organizer JPEG. The change saves work after the road has been decoded and normalized. Its condition is exact. More than 500 pixels in the strip must have a blue channel more than 80 levels above red. The tests cover both boundaries, blue pixels outside the strip, a missing road and a returning title. Both machines built the same notebook through the normal project builder and passed 353 tests. [Threshold tests](test_title_strip.py) · [Mac build](mac-build.json) · [Linux build](linux-build.json)

## What the clocks measured

| Median, milliseconds | Mac installed | Mac trial | Linux installed | Linux trial |
| --- | ---: | ---: | ---: | ---: |
| First Space, player CPU | 13.1 | 6.8 | 13.2 | 9.0 |
| First road picture, player CPU | 6.6 | 10.1 | 3.3 | 6.9 |
| All decisions through first road picture, player CPU | 21.9 | 18.5 | 19.2 | 18.2 |
| First Space, complete reply | 17.1 | 10.9 | 19.6 | 35.9 |
| All replies through first road picture, summed elapsed time | 31.8 | 28.4 | 47.7 | 62.7 |

The first Space used less CPU in all eight pairs. Computing the road colors moved to the first driving turn, which got more expensive on both hosts. All four Mac pairs and three Linux pairs saw identical frames through that turn. On those matched starts the CPU saving through the first road picture was **15% on Mac and 5% on Linux**. The elapsed time on Linux went up. In the separate traced request both contestants pressed Space. Only the installed contestant entered the full color routine on that picture. [Pictures and timing comparison](opening.png) · [Every pair, including the unmatched start](results.json)

In the unmatched Linux trial, the opening reply took 116 ms elapsed and used 13 ms of player CPU. The next scheduled picture was missed and that run scored 31. Its paired control missed a later turn and scored 32. All seven other pairs tied at 32. Both notebooks delivered 115 of 116 short-race decisions on Linux and 116 of 116 on Mac.

## Four-game outcome

The Mac trial delivered all 596 decisions. Linux delivered 593 of 596, including all 149 in the race. Both hosts matched their installed contestant's pictured outcomes. The game displays showed 169 racing points, 20 maze points, at least 29 seconds in Cavebots and $540 on Mac or $550 on Linux in the flight game. All three missing Linux turns were in the maze. The two longest return delays after the player chose its move were 130 and 144 ms. A third reply spent 177 ms waiting to reach the player after the request was ready.

The short-race score and the missed Linux turns failed the registered selection criteria. I kept the installed contestant on both machines. [Linux timings](linux/ordinary/results.json) · [Mac timings](mac/ordinary/results.json) · [Installed notebooks](registry.json)

## How the comparison works

Each host ran four pairs of six-second races with fresh notebook processes, the July 23 practice date and the organizer’s normal deadlines. The order alternated between notebooks. The first Space measurement uses every start. For the opening total, the verifier matches the frame numbers and JPEGs through the first racing picture, then sums the decision CPU in each run before taking the median. The full reply clock also includes time preparing the request, sending it to the notebook and receiving the action. [Protocol frozen before play](protocol.json)

Each host then ran the trial once on all four public organizer games for 30 game seconds per game. The score comparison uses the same-host installed reference. A separate replay of an archived organizer request traces the exact functions reached on the title. The timing comparison uses the original paired games. [Original pictures and receipts on Mac](mac/) · [Original pictures and receipts on Linux](linux/)

## Returning to the menu

I also fed both frozen players the same 1,794 recorded observations from six earlier races, including each observation's held keys, pending controls and recent pictures. They chose the same action on every observation. The recordings contain 21 distinct finish cards with a pictured score. Both players pressed Space on all 495 callbacks where one of those cards was visible. Nine of those presses followed a remembered car location and exercised the existing full-road check. These are replays of the recorded trajectories. [Counts for each race](restarts.json) · [Replay code](restart_replay.py)

## Reproduce

Run `python verify.py` with Pillow, NumPy and Polars to recheck the pictures, controls, two clocks, scores and installed identities. `python draw.py results.json opening.png` rebuilds the figure. To build the trial, run `python build.py /path/to/isolated-project installed.ipynb trial.ipynb` on a checkout that builds the pinned parent. [Notebook and source hashes](identity.json)
