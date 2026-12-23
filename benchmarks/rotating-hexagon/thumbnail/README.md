# Faster reads of the same Hextris board

The released player spends about 68% of its decision CPU preparing its board image on the recorded December and March boards. The candidate decodes each camera with Pillow, compares the new RGB bytes with the previous frame, and reuses a bilinear filter result only where all the contributing bytes match.

## Registered comparison

Compare all 4,417 original short-game cameras with the released thumbnail, byte for byte. Replay December and March through both frozen participants. On Ubuntu use the same allowed logical CPU and alternate eight passes. Require the median CPU for all 149 decisions to fall by at least 25% on each board.

Play a fresh one-minute Hextris board in the stock practice organizer, using the registered date and salt below. Check all 299 controls, 1,196 delivered frames, the final pictured score and the complete game clock. Record participant and gateway clocks separately. The trial must also rebuild from its source archive, load all six native helpers and pass its installed tests. [Board and order](course.json) · [Original camera archive](../archives.json)
