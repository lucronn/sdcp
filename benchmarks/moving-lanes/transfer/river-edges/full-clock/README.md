# Where the fifth frog went

At 90 seconds, the March recording ended with four frogs home and another on the river. I gave the same notebook ten minutes on the same course. The first **449 controls and 1,796 pictures** matched exactly. The leftmost bridge bay stayed empty. The final frog rode a log to the right edge, and the camera showed **Game Over at 130.65 seconds**. [Watch the 11-second replay](the-last-log.mp4) · [See the final log](the-last-log.mp4#t=9)

The four arrivals were confirmed at 26.8, 34.6, 69.8 and 79.8 seconds. The referee followed each frog through all eleven rows and independently counted occupied bays on consecutive frames. The organizer drew 12,000 pictures and delivered 11,988. The notebook answered 2,997 of 2,999 scheduled turns. Both missing turns, at 251.8 and 252.2 seconds, came after the game had ended. Every available acknowledgment succeeded. [Original scorecard](result.json) · [Registration before play](https://github.com/lucronn/sdcp/issues/143#issuecomment-7966335297)

To reproduce the result, extract the two game directories and the frozen notebook from the archive. Run the command below with Python 3.12, Pillow, NumPy and Polars. The referee matches the terminal lettering against a previously verified Game Over picture and records any other lettering separately. [Download both originals](https://github.com/lucronn/sdcp/releases/download/moving-lanes-evidence/march-full-clock.tar.zst) · [Archive size and checksum](archive.json)

```sh
python compare.py /path/to/edge-1-march /path/to/full-march-edge --check result.json
```
