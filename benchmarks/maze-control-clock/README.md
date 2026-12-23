# Playing the maze without choosing the moves

Why does 30 seconds of a maze take more than a minute on x86-64? I compared the released contest notebook with a test player that already knew every move. Cutting the CPU time spent choosing moves by **97.6–98.1%** saved at most **0.4 seconds** of elapsed time. On ARM64 one run took exactly as long and the other took a tenth of a second longer, at the organizer’s reported precision. [Watch the side-by-side replay](https://lucronn.github.io/sdcp/#milestone-playing-the-maze-without-choosing-the-moves)

The earlier ten-minute rehearsal of a previous release reached **342 of 600** maze seconds on x86-64 and **420.65 of 600** on ARM64. This comparison uses the current selected notebook on two four-CPU Ubuntu 24.04 hosts running headless Chromium with SwiftShader. The ten-minute contest-readiness test remains open. [Earlier full rehearsal](../submission-output/public-roster/hosted-linux/) · [Readiness issue](https://github.com/lucronn/sdcp/issues/94)

| Linux host | Seed | Decision CPU, live → playback | Real seconds, live → playback | Time saved |
| --- | --- | ---: | ---: | ---: |
| x86-64 | A | 2327 → 45 ms | 75.3 → 75.1 | +0.3% |
| x86-64 | B | 2398 → 45 ms | 77.7 → 77.3 | +0.5% |
| ARM64 | A | 1463 → 35 ms | 50.4 → 50.4 | +0.0% |
| ARM64 | B | 1463 → 35 ms | 50.4 → 50.5 | -0.2% |

The organizer gave A and B different numeric seeds, but the notebook saw the same 596 camera pictures and sent the same 149 controls in both. That gives two run orders on **one route**. Each of the four live/playback comparisons matched all 596 pictures and all 149 controls and held-key states. All ten runs finished, drew 600 pictures and reached a pictured best of 20. The organizer returned no raw score and saved 0.0 each time.

The reply clock shows where to measure next. On x86-64 A, serialization through reply fell from **3.86 to 1.34 seconds**. The time between replies and subsequent requests rose from **70.36 to 72.73 seconds**. The episode ended 0.2 seconds sooner. None of the four comparisons reached the registered 10% saving.

## How the comparison works

The released notebook takes the organizer’s camera pictures and chooses a move. The test player reads the control the notebook chose earlier. It can use that control only when the organizer supplies the same frame number and the identical decision picture. The checker also compares all four camera pictures per turn, the requested control, the observed held keys and each available acknowledgment from the game.

Each host played five times in a fresh browser and participant process per run. Seed A ran live, then playback. I recorded seed B once to make a tape, played it back, then ran the released notebook again. Reversing the measured order helps reveal an advantage from running second. Each host contributes one pair per order. I registered an 80% cut in decision CPU and a 10% cut in episode time in **both** orders before calling a gain on that host. [Registered test](https://github.com/lucronn/sdcp/issues/94#issuecomment-7934563561) · [Protocol and thresholds](registration.md)

## All ten runs

| Linux host | Run | Game seconds | Episode seconds | Load seconds | Drawn | Controls | Request to reply, ms¹ | Between requests, s¹ | Pictured best² |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| x86-64 | A-live | 30 | 75.3 | 21.4 | 600 | 149 | 3860 | 70.36 | 20 |
| x86-64 | A-playback | 30 | 75.1 | 20.0 | 600 | 149 | 1344 | 72.73 | 20 |
| x86-64 | B-record | 30 | 74.6 | 19.6 | 600 | 149 | 3911 | 69.66 | 20 |
| x86-64 | B-playback | 30 | 77.3 | 19.7 | 600 | 149 | 1394 | 74.88 | 20 |
| x86-64 | B-live | 30 | 77.7 | 20.1 | 600 | 149 | 4071 | 72.54 | 20 |
| ARM64 | A-live | 30 | 50.4 | 16.6 | 600 | 149 | 2280 | 47.45 | 20 |
| ARM64 | A-playback | 30 | 50.4 | 15.7 | 600 | 149 | 803 | 48.94 | 20 |
| ARM64 | B-record | 30 | 50.5 | 15.7 | 600 | 149 | 2269 | 47.48 | 20 |
| ARM64 | B-playback | 30 | 50.5 | 15.7 | 600 | 149 | 799 | 48.96 | 20 |
| ARM64 | B-live | 30 | 50.4 | 15.7 | 600 | 149 | 2255 | 47.45 | 20 |

¹ The first interval starts when the gateway begins serializing a decision and ends when it receives the reply. The second sums the gaps between that reply and the start of the next request. Those gaps include applying controls, running the browser, drawing, capturing the next pictures and any pacing. The clocks do not break out those costs individually. Loading is timed separately.

² The practice reader reports the highest score visible in two consecutive decision pictures where floor × nutrients equals the displayed score. The organizer’s own raw and saved score fields appear in the machine-readable results.

## Check the evidence

Each download contains its host details, every game’s organizer JSON and Parquet output, the callback clocks, original camera JPEGs and the controls. The checker verifies the downloads, rebuilds the selected notebook and recomputes the reported results from those files. Use Python 3.12 and Zstandard. From the publishing checkout run

```sh
uv run --no-project --python 3.12 --with Pillow==13.0.0 --with polars==2.2.0 --with numpy==2.5.5 python benchmarks/maze-control-clock/verify.py /tmp/sdcp-maze-clock
```

[Measurement JSON](results.json) · [Download the originals](https://github.com/lucronn/sdcp/releases/tag/maze-control-clock-evidence) · [Archive sizes and SHA-256](archives.json) · [Selected notebook and source identities](identity.json)

Both native jobs in the first attempt stopped during setup when the optional cgroup quota file was missing. I made that field optional. The completed jobs recorded their actual CPU affinity and used the registered games and order. [Setup attempt](https://github.com/lucronn/sdcp/actions/runs/50955567655) · [Native games](https://github.com/lucronn/sdcp/actions/runs/50955721243)

## Checking a ten-minute maze score in under a second

The released player reached **9,102 pictured points** on floor 74 in the ten-minute stock Mac maze. Checking all 2,999 decisions from the top 40 rows of each picture took **0.94 seconds**, down from **10.72 seconds** for the full JPEGs. The score download is **14.5 MB** and the full camera is **505.4 MB**. Both reproduced every confirmed score change at the same frame. [Original score strip, four timing pairs and both downloads](https://github.com/lucronn/sdcp/blob/main/benchmarks/maze-control-clock/headless-mesa/score-check.md)

## Recording a minute of maze scores in 1.43 MB

The Mac maze player made the same 299 decisions in a new one-minute run. Its scoreboard archive used **1.43 MB** for pictures represented by **108.5 MB** of distinct full JPEGs. Every picture and command matched, and seven accepted replies landed one frame apart between runs. On the separate ten-minute recording, checking all 2,999 decisions took **1.59 s on x86 Linux** (down from 16.89 s) and **2.09 s on ARM Linux** (down from 18.74 s). [Original measurements, capture command and recording](https://github.com/lucronn/sdcp/blob/main/benchmarks/maze-control-clock/headless-mesa/score-check.md)

## How much of the ten-minute maze fits on Linux?

With the same player and 14-minute wall limit, the Mesa renderer took x86-64 from **4:50 to 7:36** of maze play. ARM64 went from **7:48 to 7:23**. Every input due before cutoff was applied. Each run ended one drawn frame short of its last clock tick, and all four hit the time limit before ten game minutes. Mesa stays an experiment. The replay shows the separate Mac run that reached **9,102 pictured points**. [Four clocks, original organizer records and score evidence](https://github.com/lucronn/sdcp/blob/main/benchmarks/maze-control-clock/headless-mesa/README.md) [Watch the game cameras](headless-mesa/maze-headless-clock.mp4#t=0.1)

## Testing the maze clock on a second board

On February 23’s two-minute practice maze, the new final-five-seconds rule and the released player both scored **494 points**. All **599 pictures and moves** matched. The new notebook passed **701 tests**, both save layouts and a separate four-game check that reproduced all 596 stock controls. [Game cameras, measured scores and downloadable notebook](https://github.com/lucronn/sdcp/blob/main/benchmarks/maze-control-clock/last-stairs/february.md)

## Which way to turn with 4.6 seconds left

The released maze player reproduced all 2,999 moves on its original January camera. The new player matched the first 2,976, then turned right toward stairs three steps away. Going up was worth 122 points and a flower was worth 74. The first live attempt ran out of wall time at 9:46, before the five-second rule could act. [See the shared picture and both moves](https://github.com/lucronn/sdcp/blob/main/benchmarks/maze-control-clock/last-stairs/same-picture.png) · [Read the clocks, controls and original recordings](https://github.com/lucronn/sdcp/blob/main/benchmarks/maze-control-clock/last-stairs/original-decision.md)

## Two more boards for the five-second maze rule

March showed 442 points for the release and 442 for the challenger. All 599 pictures and moves matched. August showed 504 points for the release and 494 for the challenger. The first different move came at 116.4 game seconds. February tied at 494. [Both score records](https://github.com/lucronn/sdcp/blob/main/benchmarks/maze-control-clock/last-stairs/held-out.json) · [Original game cameras](https://github.com/lucronn/sdcp/releases/tag/maze-finish-clock) · [Native games](https://github.com/lucronn/sdcp/actions/runs/51234379085)

## Two flowers beat the stairs

Both players had 468 points with 3.6 seconds left. The new rule reached the stairs in 2.8 seconds for 26 points. The released player collected two flowers worth 18 each and won **504–494**. Both delivered all 599 decisions. [Pictured scores, clock and original August game](https://github.com/lucronn/sdcp/blob/main/benchmarks/maze-control-clock/last-stairs/august-score.md) [Watch the game cameras](last-stairs/august-two-flowers.mp4#t=0.1)

## Reading the maze scoreboard in one pass

The released player made 28,872 small scoreboard crops in two minutes of maze play. A single scan now finds the ink for its existing digit reader. Reading 599 scoreboards took **62.55 ms** of Mac CPU, down from **154.20 ms**. Counting full decisions, including the game pictures, CPU fell **4.7%**. All **4,796** recorded moves matched across four games. [Timings, source and original pictures](https://github.com/lucronn/sdcp/blob/main/benchmarks/maze-control-clock/scoreboard-columns/mac.md)

## Two hosts read the same maze scoreboards

The one-pass reader used 59.4% less scoreboard CPU on the Mac and 63.0% less on Ubuntu. Across all 599 full decisions the savings were 4.7% and 2.6%, respectively. Both rebuilt players reproduced all 4,796 controls. The timing requirement held the candidate out of the selected release. [All turn timings and fidelity checks](https://github.com/lucronn/sdcp/blob/main/benchmarks/maze-control-clock/scoreboard-columns/compared-hosts.json) · [Ubuntu originals](https://github.com/lucronn/sdcp/actions/runs/51236849482)

## Keep two visible flowers before the exit

The revised maze player now takes the turn toward two visible flowers with 3.6 seconds left on the August replay. All 599 August moves matched the released player, as did every move in February and March. On January's camera it still turned toward the stairs with 4.6 seconds left. The rebuilt notebook passed 705 tests. I registered a separate two-minute October game on Ubuntu to see whether this decision improves an independent score. [Four original decision traces, frozen player and comparison criteria](https://github.com/lucronn/sdcp/blob/main/benchmarks/maze-control-clock/last-stairs/two-flowers/README.md)

## The release decision for the maze scoreboard

The released player stays selected under the registered thresholds. Both save layouts passed. 4 of four short stock games qualified, and the packaged source passed 698 tests. [Selection, scores and source hashes](https://github.com/lucronn/sdcp/blob/main/benchmarks/maze-control-clock/scoreboard-columns/selection.json) · [Both hosts’ timings](https://github.com/lucronn/sdcp/blob/main/benchmarks/maze-control-clock/scoreboard-columns/compared-hosts.json)

## Checking which parts of a maze JPEG changed

On 105 consecutive February picture pairs the median change covered 21 of 63 horizontal bands. A native experiment returned all 19.2 MB of the original RGB across four controlled pictures, including a change right on a band boundary. The current test asks whether checking for unchanged regions saves CPU once the comparison itself is counted. [Frozen code, controlled cases and timing criteria](https://github.com/lucronn/sdcp/blob/main/benchmarks/maze-control-clock/jpeg-bands/README.md)

## Reusing two-thirds of the maze pixels

Across 1,448 original game pictures the decoder reused 62,097 of 91,224 bands (68.1%). Every one of the 6.95 billion RGB bytes matched on both machines. Decoding 489 February pictures took 1.699 → 1.600 seconds of Mac CPU (5.8% less) and 3.131 → 3.749 on Ubuntu (19.7% more). The release keeps its existing decoder. [Per-picture timings, source and original tests](https://github.com/lucronn/sdcp/blob/main/benchmarks/maze-control-clock/jpeg-bands/README.md) [Watch the game cameras](jpeg-bands/maze-pixel-bands.mp4#t=0.1)

## What the final five seconds bought in the maze

The dedicated January pair showed 9,102 points for the release and 9,225 for the challenger. The first different move came at 595.4 game seconds. The three held-out boards supplied no qualifying scoring gain. The first January attempt ended at 9:46, before the new rule could act. The released player remains selected. The video shows the two January cameras. [Scores, clocks and first moves](https://github.com/lucronn/sdcp/blob/main/benchmarks/maze-control-clock/last-stairs/results.json) · [How to reproduce the numbers](https://github.com/lucronn/sdcp/blob/main/benchmarks/maze-control-clock/last-stairs/outcomes.md) [Watch the game cameras](last-stairs/last-five-seconds.mp4#t=0.1)

## The October maze with two visible flowers

With 4.6 seconds left, the released player went left and the revised player took the stairs. At the last shared camera the revised player led **285–266**. The wall limit stopped the two runs at 117.65 and 116.2 game seconds, respectively. The registered comparison required 120. [Original scores, pictures and player downloads](https://github.com/lucronn/sdcp/blob/main/benchmarks/maze-control-clock/last-stairs/two-flowers/october.json) · [Ubuntu run](https://github.com/lucronn/sdcp/actions/runs/51238618462) [Watch the game cameras](last-stairs/two-flowers/october-maze.mp4#t=0.1)

October offered no flowers on the proposed route. On the winning January and August recordings, the revised player reproduced all 2,999 and 599 moves respectively. [Decision traces and the final January images](https://github.com/lucronn/sdcp/blob/main/benchmarks/maze-control-clock/last-stairs/two-flowers/opportunities.json)

## The two-flower contestant on the four stock games

The revised maze notebook passed its 705 installed tests and both competition input layouts on Ubuntu. All 596 controls and original pictures matched the release across four standard half-minute games. [Frozen notebook](https://github.com/lucronn/sdcp/releases/download/maze-two-visible-flowers-trial/sdcp-contest.ipynb) · [Reproducible source](https://github.com/lucronn/sdcp/releases/download/maze-two-visible-flowers-trial/practice-source.tar.gz) · [Original stock scores and save records](https://github.com/lucronn/sdcp/blob/main/benchmarks/maze-control-clock/last-stairs/two-flowers/stock-qualification.json)

## Where 30 game seconds go on Linux

On x86-64 Ubuntu, 30 seconds of maze play took **61.9 real seconds**. The organizer spent **51.1 seconds waiting for Chromium to deliver pictures**. Switching off Chrome’s frame-rate limit took 63.4 seconds. Across 16 runs of the maze and the space game, all 4,768 paired camera pictures matched. The new setting missed the 10% speed target in both games on both hosts. [Both hosts’ clocks and verified controls](https://github.com/lucronn/sdcp/tree/main/benchmarks/maze-control-clock/frame-pacing) · [Original cameras and run records](https://github.com/lucronn/sdcp/releases/tag/stock-game-frame-pacing) [Watch the game cameras](frame-pacing/two-game-clocks.mp4#t=0.1)
