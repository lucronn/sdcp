# Faster reads of the same Hextris board

The released player spends about 68% of its decision CPU preparing its board image on the recorded December and March boards. The candidate decodes each camera with Pillow, compares the new RGB bytes with the previous frame, and reuses a bilinear filter result only where all the contributing bytes match.

## Measured results

The two notebooks played the same one-minute Hextris game on Ubuntu. All **299 decisions** and **1,196 camera frames** matched. Both finished with **246 points** on the board. Median CPU per live decision went from **2.365 to 1.988 ms**. The whole request, including delivery, went from **4.940 to 4.576 ms**. The raw organizer score for this game was empty and its saved numeric score was zero. The pictured score comes from the final camera image. [Replay](april.mp4) · [Final score](final-board.jpg) · [Fresh game records and both timing clocks](results.json)

On the two archived boards the revised player used **39.7%** and **42.7%** less CPU on Ubuntu. It decoded every incoming picture and checked which source pixels had changed before resizing those areas. All **4,417** archived thumbnails matched the released reader byte for byte. The table shows median participant CPU for all 149 decisions over eight alternating passes. The Linux workers shared one pinned logical CPU.

| Recorded board | Mac released | Mac revised | Ubuntu released | Ubuntu revised |
| --- | ---: | ---: | ---: | ---: |
| December | 146.5 ms | 103.1 ms | 352.2 ms | 212.4 ms |
| March | 145.3 ms | 100.3 ms | 357.7 ms | 204.8 ms |

The camera code also shares a filter with the existing maze reader. On all 328 distinct Blarglike images from a public opening, both native readers and Pillow produced identical 720 × 480 boards. The candidate reproduced 1,046 recorded decisions across all four public games. Off Line used a two-minute recording that retained the complete scheduled key program. The other three used 30-second openings. [Maze pixel comparison](maze-pixels.json) · [Public-game control checks](public-moves.json)

The packaged source passed 748 tests and loaded six native helpers on Mac and Ubuntu. The contest workspace rebuilt the same notebook byte for byte and passed [750 development tests](workspace.json). I selected the faster notebook as the contest download. [Eight Ubuntu timing passes](ubuntu-cpu.json) · [Eight Mac timing passes](mac-cpu.json) · [Pixel digest](mac-pixels.json) · [Download the tested files](https://github.com/lucronn/sdcp/releases/tag/exact-puzzle-thumbnail) · [Native run](https://github.com/lucronn/sdcp/actions/runs/51352259959)

Hextris is by Logan Engstrom, Garrett Finucane, Noah Moroze and Michael Yang. [Original game](https://github.com/Hextris/hextris)

## Registered comparison

Compare all 4,417 original short-game cameras with the released thumbnail, byte for byte. Replay December and March through both frozen participants. On Ubuntu use the same allowed logical CPU and alternate eight passes. Require the median CPU for all 149 decisions to fall by at least 25% on each board.

Play a fresh one-minute Hextris board in the stock practice organizer, using the registered date and salt below. Check all 299 controls, 1,196 delivered frames, the final pictured score and the complete game clock. Record participant and gateway clocks separately. The trial must also rebuild from its source archive, load all six native helpers and pass its installed tests. [Board and order](course.json) · [Original camera archive](../archives.json)
