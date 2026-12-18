# Reusing unchanged parts of the maze picture

One VPS game took 148 ms inside the agent to choose an up arrow. I kept the 16 original pictures leading up to that turn. On those pictures, the selected notebook used **281 ms** of CPU in total. The candidate used **159 ms** and returned the same 16 moves. On Mac the same comparison went from **119 ms to 71 ms**. Each number is the median of nine paired runs through the full contest agent. [Saved game pictures](../../decision-timing/race-request-preparation/picture-strips/linux-maze-opening.tar.gz) · [Timing and release checks](results.json)

![Original maze picture beside four bars comparing total decision CPU on Mac and VPS](opening-cpu.png)

The candidate still decodes each JPEG. To read the maze, it resizes the board and classifies 600 tiles. If every source pixel feeding a previously filtered section is identical, it reuses that result. Changed sections go through the full filter. On 285 observations per host, the entire resized RGB board, tile readings and HUD matched. The controls also exercised format changes, a missing native helper and switching back to the original geometry. [Filter implementation](../maze_filter.c) · [Optical comparison](optics.py) · [269-observation source archive](https://github.com/lucronn/sdcp/releases/download/maze-exact-inputs/maze-filter-inputs.tar.gz)

On the last picture, median participant CPU fell from 17.8 to 10.7 ms on the VPS. In a separate instrumented replay, resizing took 10.2 ms in the selected notebook and 2.5 ms in the candidate. The original game recorded only the total 148 ms inside the agent. Its internal timing breakdown is unknown. [Nine VPS pairs and diagnostic readings](linux-opening.json.gz)

## The turn the Mac missed

Both notebooks reached floor 6 in 48 game seconds and displayed the same score, 72. The selected notebook received all 239 turns. The candidate received 238. At frame 180, both saw the identical picture and chose to wait. The candidate spent **0.09 ms** inside the agent. The full reply took **162.29 ms**, and the simulator had rendered frame 185 by the time it applied the reply. The next scheduled turn had been frame 184. The selected notebook took 2.98 ms for the whole exchange on that picture. [Picture at frame 180](turn-180.jpg) · [Candidate journal](games/mac-candidate.json.gz) · [Selected journal](games/mac-parent.json.gz)

On the VPS, the two fresh games matched on **all 239 frames, source JPEGs and chosen controls**. Both showed 72 points on floor 6 at frame 948. Median decision CPU fell from **13.0 to 8.8 ms** in those games. [Selected VPS game](games/linux-parent.json.gz) · [Candidate VPS game](games/linux-candidate.json.gz)

## Selection

The candidate needed to retain the selected notebook’s maze score and lose no additional turns on either host. It also needed all 149 scheduled turns in four separate 30-second games on each host. Each game completed without an agent error, refused move or dropped action. The one missing Mac turn in the 48-second comparison kept the candidate out. Both hosts still select notebook `bacada55`. [Predeclared criteria](https://github.com/lucronn/sdcp/issues/22#issuecomment-7844669009) · [Selected links and source digests](registries.json)

| First runs | Mac | VPS |
| --- | ---: | ---: |
| Selected maze, score and delivered turns | 72 · 239/239 | 72 · 239/239 |
| Candidate maze, score and delivered turns | 72 · 238/239 | 72 · 239/239 |
| Candidate four-game circuit | 596/596 | 596/596 |
| Project tests passed with the candidate | 342 | 282 |

The circuit covered Off Line, Blarglike, Cavebots and Asteroid Capitalist. Mac played the candidate maze first. The VPS played the selected maze first. Each host ran its circuit last. [Mac circuit](games/mac-circuit.json.gz) · [VPS circuit](games/linux-circuit.json.gz) · [Run order](run-order.json) · [Mac tests](mac-suite.log) · [Linux tests](linux-suite.log)

## Recheck the measurements

Run `python3 check.py` in this directory to recalculate the summaries, missed turns and selection decision from the recorded journals. With Pillow installed, `python3 opening_pictures.py --verify` decodes the original 16 JPEGs, resizes every board from scratch and checks the full RGB bytes against both hosts’ recorded hashes.

`python3 build.py PARENT_NOTEBOOK ../candidate.patch NEW_DIRECTORY` reproduces the candidate from the pinned parent notebook. `python3 extract_runtime.py NOTEBOOK NEW_DIRECTORY EXPECTED_SHA256` materializes its Python modules and compiles its native helpers. `opening.py` runs new processes for each entrant and checks the chosen controls against the original game. `pack.py` reconciles the practice receipt, organizer result, Parquet row, participant timings, opening pictures and score picture before exporting a journal. [Notebook and source digests](identity.json) · [Predeclared comparison](https://github.com/lucronn/sdcp/issues/22#issuecomment-7844669009)

The saved practice journal supplies each frame number, time and preceding action. The game description, controls, viewport and tool catalog come from the original public opening request. To reconstruct those fields, run `python3 opening.py fields ORGANIZER_KIT ../../decision-timing/race-request-preparation/picture-strips/linux-new.wires.tar.gz`. [Recorded fields](opening-fields.json) · [Source request archive](../../decision-timing/race-request-preparation/picture-strips/linux-new.wires.tar.gz)
