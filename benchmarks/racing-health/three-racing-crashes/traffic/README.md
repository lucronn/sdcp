# Three obstacles in the car’s path

The selected racer can spend one hit when its health is full. I changed how it prices that hit when three separate orange obstacles sit in the column it will occupy after its current steering. It measures the orange squares and the gaps between them from the camera. [Registered test](registration.md) · [Source change](planner.patch)

On the three-crash road the general notebook scored **680 with 0 crashes**, against **218 with 3 crashes** for the selected notebook. [Watch both live cameras](traffic.mp4) · [Download the frozen candidate](https://github.com/lucronn/sdcp/releases/download/racing-three-obstacle-reader/trial.ipynb)

| Road | Previous score / crashes | Three-obstacle reader |
| --- | ---: | ---: |
| Z3 (473280) | 218 / 3 | 680 / 0 |
| S | 648 / 0 | 648 / 0 |
| T | 662 / 0 | 660 / 0 |
| E | 691 / 0 | 691 / 0 |
| A | 161 / 0 | 161 / 0 |
| New road (541409) | 662 / 0 | 662 / 0 |

On the first attempts the candidate missed frame 8 on T and the selected notebook missed frames 8 and 12 on the new road. The table uses the one registered repeat for each. [Both original attempts](first-primary.json) · [Repeat plan](repeat.md)

Each result uses the best photographed score in one life and counts every crash. The five long roads ran for two minutes, and refill course A ran for 30 seconds. Both drivers received all 3,144 scheduled decisions in the six eligible pairs. The candidate missed the registered criteria. The low-health racer stays selected. The four protected roads scored 2,160 against 2,162. [Full scores and checks](primary.json) · [Original downloads](archives.json) · [Printed crash scores](primary-cards.png)

On T, both cars stayed alive. Their first 1,851 pictures matched. At 92.20 seconds the candidate sent a single down key where the release waited. At 92.75 seconds the HUD showed 512 for the candidate and 513 for the release. From the final matching picture to the end the candidate was purple for 25 frames when the release was green, and green for 21 when the release was purple. One picture had no stripe color for either notebook. The final score was **660 to 662**. [Native stripe readings and accepted keys](t-score.json) · [Selection decision](decision.json)

On Z3 the general notebook first steered differently from the selected notebook at 33.60 seconds. Their first 677 native pictures matched. It reached the same turn independently as the 675-point single-reply experiment, then chose another steering reply at 34.20 seconds. [First changed controls and camera pictures](z3-camera.json)

On the 17 original roads the frozen candidate reproduced 9,724 of 9,733 recorded replies. Only T, V and Z3 had differences, with two, one and six changes respectively. Its own source package reproduced the notebook and passed all 724 installed tests. [All changed replies](archived.json) · [Portable package identity](package.json)

With Python 3.12, a C compiler, libjpeg, patch, zstd and the [practice dependencies](../../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt), run the verifier from this directory with a new output path.

```sh
python verify_pairs.py /tmp/sdcp-three-obstacles
```
