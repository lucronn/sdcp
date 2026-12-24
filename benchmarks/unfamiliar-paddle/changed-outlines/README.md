# Redrawing the edges that moved

In these practice games the camera sends a new JPEG as the ball moves. The previous player decoded it and measured all 120,000 positions to find the edges. The new reader still decodes each picture. It checks small rectangles against the preceding grayscale picture. A rectangle can keep its outline only if every source pixel used by the filter, including the one-pixel border, is identical. The first picture, a new size or a new threshold requires a full calculation. The player still determines its next move from the current evidence.

Two seconds into the recording, the Breakout clock reads 17.0 seconds. Only **4,096 of 120,000** edge positions needed recalculation. Both readers found exactly the same outline. Green marks the rectangles the compiled reader actually recalculated. Each displayed outline was also checked separately with Pillow. [Watch Breakout and Pong](../../../media/practice-demos/changed-court-outlines/only-the-moving-edges.mp4) · [Rebuild the movie](film.py)

The same code processed **165 recorded frames** of text editing in Mousepad and GNOME Text Editor. It recalculated 35,810 of 129,612 edge positions and matched every byte of the full reference. The editor test measures correctness and work on the recorded text fields. [Original editor sequences](../../../site/word-history/readings.json)

## Whole-player results

The two readers returned the same 447 controls on the archived cameras. All **882 outlines** matched a separate full-image filter byte for byte on Mac and Ubuntu. SDCP recalculated **2,071,552 of 105,840,000 edge positions** across the three recordings. It still decoded the JPEGs and checked the source pixels on every read.

| 30-second recording | Edge positions recalculated | Mac CPU, old → new | CPU saved | Ubuntu CPU, old → new | CPU saved |
| --- | ---: | ---: | ---: | ---: | ---: |
| Keyboard Breakout | 2.26% | 175.8 → 160.7 ms | 8.6% | 404.3 → 373.7 ms | 7.6% |
| Keyboard Pong | 1.74% | 145.9 → 129.4 ms | 11.3% | 332.2 → 271.7 ms | 18.2% |
| Mouse Breakout | 1.86% | 103.0 → 89.3 ms | 13.3% | 239.7 → 165.8 ms | 30.8% |

Each time is the median of seven runs. It counts CPU time on the participant thread across all 149 decisions in a 30-second episode. Keyboard Breakout missed the 10% target on both hosts. The new notebook is an experimental download. [Every Mac sample](timing-mac.json) · [Every Ubuntu sample](timing-ubuntu.json) · [Full Linux run](https://github.com/lucronn/sdcp/actions/runs/51683529554)

On fresh 30-second games, **4 of 4** same-host pairs matched every control and picture. The two versions matched on **596 controls and 2,384 camera frames** in total. Both versions removed 14 bricks on each host. [Mac games](fresh-mac.json) · [Ubuntu games](fresh-ubuntu.json) · [Live decision and gateway times](live-latency.json)

## Reproduce the comparison

The initial commit sets a 10% CPU threshold on each keyboard game. The benchmark times full participant decisions from exactly the same archived camera and input history, seven times in alternating order. A second comparison plays matched, fresh 30-second native games and audits every returned control and delivered picture. CPU timings, delivery times and game results measure different things. [Registered criteria](registration.md) · [Original cameras](../pointer/acknowledged/mac/) · [Notebook source changes](reader.patch) · [Tracked issue](https://github.com/lucronn/sdcp/issues/219)

With the organizer practice SDK and the Python packages from the Linux workflow installed, run `python hosted.py /tmp/changed-outlines` from this directory. The output directory must be new. It builds both participants, runs the installed tests, replays the archived observations and launches four real practice windows. [Hosted runner](hosted.py) · [Environment and public workflow](../../../.github/workflows/changed-court-outlines.yml)

The release contains both hosts’ original cameras, each outline receipt and the frozen notebook. To recheck the published results, download all six assets into a directory and run `python verify.py /path/to/assets` in the same practice environment. [Download the experiment](https://github.com/lucronn/sdcp/releases/tag/changed-court-outlines) · [Asset sizes and hashes](archives.json)
