# Faster board reading for the 4,266-point July maze player

The player saw the same 149 game turns and returned the same 149 controls. With the exact board filter, the whole navigator used **27.3% less CPU on Mac** and **37.4% less on Linux**. Each comparison starts a fresh process and includes the first turn. The timings cover the navigator from the incoming observation to its chosen control. [Mac pairs](mac-pairs.json) · [Linux pairs](linux-pairs.json) · [Target registered before timing](https://github.com/lucronn/sdcp/issues/22#issuecomment-7862785424)

![Seven paired full-game navigator CPU measurements for the original and filtered notebooks on Mac and Linux](navigator-cpu.png)

Each thin line connects two runs made next to each other. The heavy line connects their respective medians. Across the full game those medians were 820 ms and 585 ms on Mac, and 1,671 ms and 1,056 ms on Linux. The reported percentages use the median of the seven individual paired changes. Elapsed time fell 27.2% on Mac and 38.4% on Linux. JPEGs were loaded before timing and the board cache started empty. [Mac summary](mac-summary.json) · [Linux summary](linux-summary.json)

The filter still decodes each new JPEG. When a maze region has exactly the same contributing RGB pixels as before, it can reuse that part of the resized board. Applied to the July notebook, the existing filter reproduced all 1,036,800 normalized RGB bytes on every turn checked. All the tile readings, cells, HUD fields and controls matched. The capture contained 125 distinct pictures. The comparison covered 12 boundary and cache cases, five image-format and size cases, and 346 project tests on Mac and 286 on Linux. [Filter source](../maze-exact-reuse/maze_filter.c) · [Optical checker](../maze-exact-reuse/selected-notebook/optics.py) · [Mac tests](mac-suite.log) · [Linux tests](linux-suite.log)

The navigator called the board filter 124 times. Across those calls, it reused **89.1%** of the 24-pixel strips in the final resizing pass. On the pictured move it refreshed 484 of 14,400 strips. This was the first move closest to the median of 485. [Every reached filter call](filter-calls.json) · [Recount from the original JPEGs](filter-work.json)

![Two consecutive maze pictures with only the recomputed parts of the new board highlighted in orange](board-regions.png)

## Reproduce the comparison

Download the July inputs, then run `python verify_pictures.py maze-last-flower-inputs.tar.xz` here with Pillow installed. It checks the archive and each original JPEG, independently resizes each picture, and compares the full board digest with both recorded runs. `python check.py mac` and `python check.py linux` verify the reported CPU changes and actions against the organizer receipts. [Original pictures and navigator inputs](https://github.com/lucronn/sdcp/releases/download/maze-last-flower-inputs/maze-last-flower-inputs.tar.xz) · [Per-turn Mac readings](mac-optics.json.gz) · [Per-turn Linux readings](linux-optics.json.gz)

The [shared notebook builder](../maze-exact-reuse/selected-notebook/build.py) takes the frozen July notebook, the [original filter patch](../maze-exact-reuse/candidate.patch), a new output directory and `--parent-sha256` from the identity file. Materialize each notebook with the [runtime extractor](../maze-exact-reuse/selected-notebook/extract_runtime.py). Use `replay.py pairs HOST ORIGINAL_RUNTIME FILTERED_RUNTIME ORGANIZER_KIT EXTRACTED_INPUTS` to repeat the timed navigator runs. [Notebook and changed-source identities](identity.json)
