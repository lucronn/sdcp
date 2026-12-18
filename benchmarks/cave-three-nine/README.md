# Reading the Cavebots resource counters

I selected the revised notebook and its practice reader on the Mac and the VPS. [Requalification on the newer notebook](selection)

Cavebots printed **13 iron**. My agent read **19** in 32 original pictures. The first fix helped with threes, then I found a counter showing **239**. The old reader said 298. The first fix said 238. The second fix got all three digits. [The 32 original pictures](../cave-counter-reuse/iron-pictures.tar.xz) · [Eleven examples from the game](earlier-prints.png)

![Original game counter beside the numbers reported by each reader. The final column reads 13, 239, 18 and 9.](counter-comparison.png)

The agent usually reads each digit from an 8-by-10 template. When two candidates are close, it goes back to the original pixels. An opening on the upper left distinguishes a three from a nine. An opening on the lower left distinguishes a nine from an eight. The same checks run in the competition notebook and the practice recorder. [Code change](digit.patch) · [Notebook and source hashes](frozen.json)

## What the pictures show

| Group | Previous participant | Revised participant |
| --- | ---: | ---: |
| 35 distinct fields labeled from original pictures | 30 correct | 33 correct |
| 53 previously labeled fields | 47 correct | 47 correct |
| 16 previously labeled Linux fields | 14 correct | 15 correct |

The six correct nines on the first sheet stayed correct. Two errors remain there. The participant reads 38 as 30 and 53 as 63. [Review sheet](reviewed-fields.png) · [Labels and original sources](labels.json)

Across four earlier games the change affected **1,867 of 35,952** resource fields. It fixed 1,793 whole numbers. In 74 readings it corrected a digit while another digit remained wrong. Those 1,867 readings used just 71 distinct field images. [Counts and per-field results](optical-results.json)

I matched 46 of the 61 fields affected by the second fix to original full-color JPEGs. In this deliberately selected group, 43 whole numbers became correct. The new readings recovered 27 distinct nines and three eights whose shapes were outside the development examples. The remaining 15 fields were reviewed from their stored black-and-white inputs. [Original color crops](archive-colour-1.png) · [More color crops](archive-colour-2.png) · [All 61 inputs](archived-lower-samples.json)

On the Mac, the old reader used a median 19.06 μs of thread CPU per field, and the revised reader used 19.80 μs. The median paired increase was 0.93 μs over 14 passes through all 687 distinct inputs. This times the number reader alone. [Notebook timings](reader-times.json) · [Repeat the comparison with the public readers](profile_readers.py)

## Practice results

The first candidate finished ten minutes with 46 verified digs and 10 buildings. Its 2,999 moves matched the previous notebook. [First run](first-run/practice.json)

The second fix changed 242 balance checks in the same ten-minute Mac game. All 2,999 pictures and moves matched. The robot again dug 46 blocks, built 10 buildings and showed the battle screen for 599 seconds. [Recorded decisions](mac-full/turns.json.gz) · [Game receipt](mac-full/practice.json)

I ran both notebooks for another two minutes with a different practice seed. Only 20 of the 599 pictures differed from the default seed. Against each other, the notebooks produced identical pictures, moves, eight digs and three buildings. The local gateway returned 0.0 for both. [Seed fixed before the comparison](holdout/protocol.json) · [Earlier notebook](holdout/before-practice.json) · [Revised notebook](mac-extra/practice.json)

I labeled 104 distinct counter images from the Mac and Linux practice runs, including every changed reading and a sample of unchanged readings. The old participant got 48 right and the candidate got 101 right. This sample deliberately includes the difficult cases. The candidate retained correct readings on six distinct nine shapes and 11 eight shapes outside the development examples. [Source pictures and labels](fresh-labels.json) · [First review sheet](fresh-sheet-1.png) · [Second sheet](fresh-sheet-2.png) · [Third sheet](fresh-sheet-3.png)

## Linux timing

A fresh one-minute Linux control produced all 299 decisions using one software renderer thread. The revised reader changed 16 balance checks and zero moves in the replay. On the slowest turn, 125.0 ms of a 132.0 ms response went into preparing the request. The gateway thread spent 123.4 ms of CPU time there. On a different turn the RPC took 96.4 ms while the agent spent 0.38 ms deciding. [Raw per-turn timings](linux-baseline-relay.json.gz) · [Linux control](linux-base/practice.json)

The four-game Mac circuit delivered 149 decisions per game. The candidate's first four-game Linux circuit missed one racing decision and three maze decisions. I kept the current notebook installed while testing the cause. [Recorded gaps](linux-additional-attempts.json) · [Linux timing investigation](https://github.com/lucronn/sdcp/issues/22)

## Reproduce the measurements

From the repository root, run these commands with Python 3.11 or later and Pillow installed.

```sh
python3 benchmarks/cave-three-nine/optics.py
python3 benchmarks/cave-three-nine/check.py
```

The first check verifies the original pictures, their labels and the prior counter records. The second checks the recorded moves, game outcomes, per-turn timings and missing decisions. [Optical results](optical-results.json) · [Practice results](practice-results.json)
