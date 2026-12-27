# One more battery

I needed four charge on floor 24. I had one. Two floors earlier there was an extra battery near a moving flower. I took the long way around to find out if the battery could pay for the detour. [Watch both routes](../../../media/practice-demos/maze-station-approach/one-more-battery.mp4) · [First four minutes](results.json) · [Issue 324](https://github.com/lucronn/sdcp/issues/324)

## What happened

The first 930 replies were the same. At 186.2 seconds, SDCP pressed Up toward the battery. It caught the flower first, at 189.0 seconds. The counter went from 13 to 23. A step onto the battery took it to 28. Both players collected the battery on the way out.

| December 6 practice game | Selected player | Battery detour |
| --- | ---: | ---: |
| Floor 22, charge on entry | 19 | 19 |
| Floor 23, charge on entry | 6 | 11 |
| Floor 24, charge on entry | 1 | 3 |
| Steps to the closest battery | 4 | 4 |
| Out of charge | 204.2 s | 206.6 s |
| Highest score on Mac | 1,032 | 1,032 |
| Highest score on Ubuntu | 1,032 | 1,032 |

I gained five charge and one nutrient by floor 23. The selected player caught two flowers there. The detour caught one and spent four moves going up, down, up and down. Both reached floor 24 with 43 nutrients. The game multiplies the two numbers. **24 × 43 = 1,032.**

The [rule](station.patch) checks visible walls and batteries and prices a short diversion without counting the flower. Each time the player considers it, the next key needs a new picture and the previous key’s receipt. I used this board to design the rule. I kept the [selected notebook](../harvest-step/selection.json). I’ll test whether it helps to skip the second round trip. [Follow-up](https://github.com/lucronn/sdcp/issues/325)

## Checks

I required a higher score and another floor on both hosts. The [original comparison](https://github.com/lucronn/sdcp/blob/dd391a29a07e46f47472ad9b4ddc351fadf614f1/benchmarks/maze-reserves/station-approach/protocol.md) also required matching JPEGs. Only one of the first 931 images matched byte for byte between the original Ubuntu game and the Mac detour. All 931 decoded boards and counters agreed.

I added a Mac control after seeing the opening images, before the changed key. Within each host all 931 images matched, including the one that prompted different moves. The score tied on both hosts. [Timing of the extra control](https://github.com/lucronn/sdcp/blob/main/benchmarks/maze-reserves/station-approach/protocol.md#same-host-check) · [Ubuntu run](https://github.com/lucronn/sdcp/actions/runs/52109122802) · [Measurements](results.json)

The package passed 1,048 installed tests on each host. I checked all 102 organizer files and replayed the 1,199 decisions in each new trial from that trial’s camera. Each game had 1,198 following receipts. I checked every paid turn after the routes split until the player ran out of charge. The other three cameras reproduced **3,597 of 3,597** replies. [Earlier cameras](original.json) · [Release files and hashes](archives.json)

## Reproduce

Use Python 3.12 with the [organizer requirements](../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt), C and C++ compilers, libjpeg, Git, GitHub CLI, Zstandard and FFmpeg. From this directory, use the [selected source](https://github.com/lucronn/sdcp/releases/tag/maze-harvest-step) as `practice-source.tar.gz` and extract the organizer files into `kit`.

```sh
python -B build.py practice-source.tar.gz kit trial
python -B check_original.py assets trial/installed kit > earlier.json
diff -u original.json earlier.json
python -B verify_station.py assets trial/installed kit > measured.json
diff -u results.json measured.json
python -B show_station.py assets one-more-battery.mp4 > rendered.json
```

The [film](show_station.py) uses the two Ubuntu cameras. The dotted paths show route estimates. After the split, the arrows show the recorded keys. Each panel has its own game clock so you can compare the same pickup or landing. [Frame hashes](film.json) · [Notebook, source and recordings](https://github.com/lucronn/sdcp/releases/tag/maze-station-approach)
