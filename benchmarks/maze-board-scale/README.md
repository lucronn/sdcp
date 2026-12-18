# When half-size maze pictures lose the stairs

On two different practice floors, the full-size reader saw the stairs. Reading the same JPEG at half resolution turned that square into a wall. The navigator uses the stairs to identify a playable board.

| Original pictures compared | Pictures | Different boards | Different HUD readings |
|---|---:|---:|---:|
| Development opening | 60 | 3 | 0 |
| March 11 practice | 30 | 4 | 0 |
| March 12 practice | 29 | 1 | 0 |

There were 109 distinct images in 119 observations. All eight disagreements affected one tile each. The two held-out sequences contained 59 distinct pictures. The selector requires every board and HUD reading to match. This candidate failed that check. The trial ended before timing qualification, action comparisons or deployment.

The maze pictures measure 1600 × 1000. I initially assumed 1600 × 900 and the eligible-path check immediately failed. I corrected that dimension before the comparison. The candidate retained full-resolution HUD rows and used an 800 × 500 decode for the board. Both versions then read the board on the same 720 × 480 grid.

Run `python3 benchmarks/maze-board-scale/verify.py` with Pillow installed. It reopens the 59 held-out JPEGs and the three development pictures that changed, independently classifies the whole board at each resolution and reproduces all eight differences. The counts for the other 57 development observations are recorded in the full ledger. [Comparison ledger and notebook identities](results.json) · [Exact candidate change](reader.patch) · [March 11 floor 36](../fresh-maze/2026-03-11/pictures/fa1d3cac83b09b9a2b2994181ba8c3d51a642677ff944da24187420e31e4dd24.jpg) · [March 12 floor 6](../fresh-maze/2026-03-12/pictures/58295530294599dbe46ffb1b95f064b28ba4e821349f33a0fe511c17af3c98b0.jpg)
