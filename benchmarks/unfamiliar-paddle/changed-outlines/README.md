# Redrawing the edges that moved

In these practice games the camera sends a new JPEG as the ball moves. The previous player decoded it and measured all 120,000 positions to find the edges. The new reader still decodes each picture. It checks small rectangles against the preceding grayscale picture. A rectangle can keep its outline only if every source pixel used by the filter, including the one-pixel border, is identical. The first picture, a new size or a new threshold requires a full calculation. The player still determines its next move from the current evidence.

Two seconds into the recording, the Breakout clock reads 17.0 seconds. Only **4,096 of 120,000** edge positions needed recalculation. Both readers found exactly the same outline. Green marks the rectangles the compiled reader actually recalculated. Each displayed outline was also checked separately with Pillow. [Watch Breakout and Pong](../../../media/practice-demos/changed-court-outlines/only-the-moving-edges.mp4) · [Rebuild the movie](film.py)

The same code processed **165 recorded frames** of text editing in Mousepad and GNOME Text Editor. It recalculated 35,810 of 129,612 edge positions and matched every byte of the full reference. The editor test measures correctness and work on the recorded text fields. [Original editor sequences](../../../site/word-history/readings.json)

## Reproduce the comparison

The initial commit sets a 10% CPU threshold on each keyboard game. The benchmark times full participant decisions from exactly the same archived camera and input history, seven times in alternating order. A second comparison plays matched, fresh 30-second native games and audits every returned control and delivered picture. CPU timings, delivery times and game results measure different things. [Registered criteria](registration.md) · [Original cameras](../pointer/acknowledged/mac/) · [Notebook source changes](reader.patch) · [Tracked issue](https://github.com/lucronn/sdcp/issues/219)

With the organizer practice SDK and the Python packages from the Linux workflow installed, run `python hosted.py /tmp/changed-outlines` from this directory. The output directory must be new. It builds both participants, runs the installed tests, replays the archived observations and launches four real practice windows. [Hosted runner](hosted.py) · [Environment and public workflow](../../../.github/workflows/changed-court-outlines.yml)
