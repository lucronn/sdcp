# Trying the shield change on four more flights

The first two Mac seeds gave the shield change a $130 lead. Across four new seeds, the trial earned **$6,760** against **$6,860** (-1.5%) and finished with **12 ships** against **10**. It earned more on 1 of the four seeds, tied on 1 and earned less on 2.

| Seed | Installed game dollars | Trial game dollars | Installed ships | Trial ships | Same opening pictures |
|---|---:|---:|---:|---:|---:|
| 3638037201 | $1,720 | $1,720 | 1 | 1 | 132 |
| 2973731977 | $1,760 | $1,600 | 4 | 4 | 123 |
| 786763543 | $1,710 | $1,780 | 3 | 5 | 123 |
| 1442549236 | $1,670 | $1,660 | 2 | 2 | 127 |
| **Total** | **$6,860** | **$6,760** | **10** | **12** | |

All four seed salts, the eight-game order and both notebook hashes were fixed before the first flight. Each pair used 90 seconds per player on the public organizer. The photos stayed identical through the first different input, or throughout an identical pair, on 4/4 seeds. Across the 4 distinct installed-player seeds, 0 of 2,694 time-matched pictures were identical. The players returned 3,592/3,592 expected replies with 0 refused controls, drops or agent errors. The score is confirmed game currency read from the HUD. The organizer withheld its final score.

This batch missed the original thresholds for earnings. The original threshold was a 3% increase in combined earnings, at least as many ships in total, and complete, successful replies with matched openings. The four-seed results are separate from the two original Mac pairs and the Debian replication.

[Play the 28-second comparison](four-flights.mp4) · [All eight game receipts and paired comparisons](results.json) · [Frozen notebooks and order](freeze.json) · [Preregistration](https://github.com/lucronn/sdcp/issues/67#issuecomment-7898449830) · [Original pictures and controls](https://github.com/lucronn/sdcp/releases/download/flight-shield-recheck-evidence/confirmation-pictures.tar.gz)

## Reproduce

From the repository root with Python 3.12, Pillow and NumPy installed:

```sh
gh release download flight-shield-recheck-evidence --pattern confirmation-pictures.tar.gz
python benchmarks/flight-shield-centers/evidence.py verify --confirmation confirmation-pictures.tar.gz
```

The verifier checks original JPEG bytes, re-reads the HUD and runs the frozen steering policies against the photographed turns. The film uses the corresponding original pictures at five per second around the first control change, plus the final picture for each player. [Archive checksum](pictures.sha256) · [Film source](comparison.py)
