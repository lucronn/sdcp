# Copying the rows that repeat in a race

I changed the racing camera to filter a row once when all the contributing source pixels repeat. In the two organizer recordings, **58,859 of 95,040 rows** qualified. Both builds returned byte-identical crop bounds and RGB pixels on **1,168 distinct JPEGs** and made all **297 original steering decisions**. The independent pixel reference uses Pillow's full-image resize and channel subtraction. The initial estimate missed the second output row at the upper edge of each Mac picture. The exact count there was 29,495 of 47,680. [Row filter change](reader.patch) · [Edge and fallback tests](test_repeated_camera_rows.py) · [Criteria registered before timing](https://github.com/lucronn/sdcp/issues/304)

## What changed on the clock

I timed the complete decision from the installed participant, including image decode and steering. The table shows the median total for each notebook and the median saving calculated within each of the eight alternating pairs. Positive savings mean the revised reader used less CPU. GitHub's Ubuntu runner and the Mac each replayed both recordings.

| Test host | Recording | Complete decision CPU, release → revised | Paired CPU saved | Faster pairs | p95 per decision, release → revised |
| --- | --- | ---: | ---: | ---: | ---: |
| Mac M4 | Mac race | 116.5 → 114.1 ms | +1.74% | 6/8 | 0.873 → 0.858 ms |
| Mac M4 | Ubuntu race | 122.9 → 143.7 ms | -6.83% | 2/8 | 1.011 → 1.586 ms |
| Ubuntu x86-64 | Mac race | 330.9 → 327.3 ms | +0.81% | 7/8 | 2.441 → 2.419 ms |
| Ubuntu x86-64 | Ubuntu race | 328.7 → 385.3 ms | -16.87% | 0/8 | 2.490 → 2.854 ms |

The selection test required 3% median savings and at least six faster pairs on each recording, with p95 at most 10% slower. I kept `faint-piece-colors` selected. A follow-up timing check ran two copies of that exact same release on the Mac. The second copy measured +1.10% and -8.06% paired savings on the two recordings. Those repeatability checks are separate from the eight original pairs. [All selection criteria and results](qualification.json) · [Mac same-build control on the Mac race](mac-control-mixed.json) · [Mac same-build control on the Ubuntu race](mac-control-ubuntu-race.json)

I then alternated both native readers on the same Mac thread, using the same production Python files. Median within-block CPU savings were **+0.55%** and **-0.07%**. Running the same reader twice varied more than either effect. [Registered follow-up](https://github.com/lucronn/sdcp/issues/304#issuecomment-8113473815) · [First recording](mac-same-thread-mixed.json) · [Second recording](mac-same-thread-ubuntu-race.json) · [Reproduction code](same_thread.py)

## Fresh Off Line game

Both notebooks scored **168 points** on the fresh race on Mac and Ubuntu. The date and organizer seed changed. The opening obstacle layout matched the archived standard course. In all four games the organizer received all 149 decisions on time. On each host the paired runs had identical decision pictures and actions. The released notebook also reproduced all 149 actions when sent the revised player's exact recorded requests. Scores come from the game's display. The public organizer returned no raw score. [Watch the rows in the fresh Mac game](../../../media/practice-demos/racing-camera-rows/repeated-rows.mp4) · [Opening layout fingerprints](opening-layouts.json) · [Mac cameras and controls](mac-fresh.json) · [Ubuntu cameras and controls](ubuntu-fresh.json)

The packaged notebook passed 1,015 installed tests on each host. When both builds received the same 596 recorded requests across Off Line, Blarglike, Cavebots and Asteroid Capitalist, all controls matched on each host. [Mac actions](mac-public-starters.json) · [Ubuntu actions](ubuntu-public-starters.json) · [Independent Linux build and runs](https://github.com/lucronn/sdcp/actions/runs/52066285140)

## Reproduce

The comparison uses Python 3.12, the organizer dependencies and libjpeg. The native Ubuntu job rebuilds the selected and revised notebooks from the public sources, restores both archived races, verifies the exact requests and plays the fresh game. Run the following from this directory with a new output directory. The archive checks use per-file hashes. [Dependencies](../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt) · [Original archived race cameras](../../mixed-practice-roster/complete-camera/) · [Experimental notebook and fresh recordings](https://github.com/lucronn/sdcp/releases/tag/repeated-racing-rows)

```sh
python -B ubuntu.py /tmp/repeated-racing-rows
python -B qualification.py
```
