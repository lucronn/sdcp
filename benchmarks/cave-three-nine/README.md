# Reading the Cavebots resource counters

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

## Reproduce the measurements

From the repository root, run this command with Python 3.11 or later and Pillow installed.

```sh
python3 benchmarks/cave-three-nine/optics.py
```

The check verifies the original pictures, their labels and the prior counter records. [Optical results](optical-results.json)
