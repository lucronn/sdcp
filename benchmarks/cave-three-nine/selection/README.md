# The Cavebots iron counter

At 59.8 seconds in a fresh Mac game, the HUD showed **13 iron**. The old notebook read 19. The revised notebook read 13. The field has the same printed shape seen in the original 32 examples, in a different full game picture. [Original JPEG](pictures/11bad2c429ff4c651f51a562357e2f32dfc1bc3e3c40923c79fe077a4234222b.jpg)

![The pictured iron counter beside the two readings](iron-reading.png)

The small binary digit template loses the gap on the upper left of the three. The revised reader returns to the original glyph when a nine and a three are close matches. It also checks the lower loop when eight and nine are close. Both the notebook and the independent practice observer improved from **48 to 101 correct fields out of 104** on the existing labeled set, which deliberately includes hard cases. No previously correct field in that set became wrong. [Original labels](../fresh-labels.json) · [Runnable reader check](verify.py)

Three errors remain. The game printed **96, 159 and 259** and the reader returned **95, 169 and 269**. In each case the wrong 5 or 6 won by one bit in the 8 × 10 template. The two printed fives reduced to identical bits. [Distances from the original pictures](results.json)

## What happened in ordinary practice

The one-minute pairs used the same practice date and seed on each host. The Mac ran the parent first and the VPS ran the candidate first. Numbers separated by a slash in the first three columns are parent / revised. The last two columns count matches at decision frames both notebooks received.

| Host | Decisions | Verified digs | Verified builds | Matching pictures | Matching moves |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mac | 299 / 299 | 8 / 8 | 3 / 3 | 299 / 299 | 299 / 299 |
| VPS | 299 / 299 | 7 / 7 | 2 / 2 | 299 / 299 | 299 / 299 |

The revised participant received **596/596** scheduled turns in the four-game Mac circuit and **595/596** in the first VPS circuit. The single timed VPS repeat delivered **596/596**. The checked games used the organizer gateway, one software renderer worker on Linux and the installed practice tool-catalog option. On the VPS the revised one-minute cave game took **216.3 seconds** of wall time. On the Mac it took **60.0 seconds**. The 60 seconds refer to the game clock. [Original receipts, journals and organizer Parquet files](games) · [Criteria recorded before the runs](https://github.com/lucronn/sdcp/issues/20#issuecomment-7846711091)

The first VPS circuit skipped cave frame 312. The same frame-308 JPEG prompted the same click in both stand-alone runs and the first circuit. The full replies took 9.955 ms for the parent, 13.027 ms for the candidate and 185.384 ms in the first circuit. Only 6.767 ms of the last exchange was inside the agent. The first recording has no further breakdown of the other 178.617 ms. The repeat includes eleven clock intervals and both original timestamp journals. [Matched frame and repeat timings](results.json) · [Repeat rule recorded before play](https://github.com/lucronn/sdcp/issues/20#issuecomment-7847130281)

The repeat returned the same pictured click in 12.897 ms. Racing, maze and asteroid practice each repeated all 149 pictures and moves. Cavebots repeated 130 moves on 148 shared turns. After the skipped turn at frame 312, the first different picture came at frame 316 and the first different move at 324. The original and revised notebooks made identical moves in both full one-minute Cavebots comparisons. Those games established a better reading of the counter without a measured gameplay gain.

I selected the revised notebook and its practice reader on the Mac and the VPS. The installed notebooks then served fresh 30-second Cavebots runs with 149 decisions on the Mac and 149 on the VPS. The normal Mac builder reproduced the installed notebook byte for byte. [Installed identities and checks](installed.json)

## Reproduce

With Python, Git, Pillow and Polars installed, run the two checks from the repository root.

```sh
python benchmarks/cave-three-nine/selection/verify.py
python benchmarks/cave-three-nine/selection/verify_installed.py
```

To rebuild the participant, supply the parent notebook with the SHA-256 recorded in [identity.json](identity.json). The builder checks the old and new cell contents and both complete notebook hashes.

```sh
python benchmarks/racing-reserve/build.py parent.ipynb candidate.ipynb --evidence benchmarks/cave-three-nine/selection --patch digits.patch
python benchmarks/maze-exact-reuse/selected-notebook/extract_runtime.py candidate.ipynb trial-runtime 5b1da6dbd7cb1e37b49e683a80345ceb1c4f1f37cc500f7b56c6a420b57aa039
```

The direct participant check uses the retained original JPEGs. From the root, pass the extracted runtime, the correspondingly patched practice observer file, and the public checkout to `benchmarks/cave-three-nine/selection/grade_runtime.py`, followed by `candidate`. The Mac and Linux participant suites ran 342 and 282 tests respectively.
