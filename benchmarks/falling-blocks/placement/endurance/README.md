# Seventeen rows before game over

On a fresh board the placement player cleared 17 rows and lasted 8:16. The previous notebook cleared zero and lost at 3:01. The target was 20 rows before game over. [Registered comparison](https://github.com/lucronn/sdcp/issues/48) · [Every clear and both game-over pictures](result.json)

![Verified rows over ten minutes, with both game-over screens and the twenty-row target](ten-minutes.png)

| Ten-minute game | Rows cleared | Pieces placed before the loss | Empty cells buried in the pile | Game over |
| --- | ---: | ---: | ---: | ---: |
| Previous notebook | 0 | 14 | 48 | 3:01.20 |
| Placement trial | 17 | 72 | 20 | 8:16.20 |

The trial cleared its first row at 22.45 seconds. At 6:34.05 it cleared two rows together, reaching 17. It lasted another 1:42 without clearing a row. Each counted row has a picture showing the piece at its final position and another showing the field after the clear. For each loss, the last piece added two visible squares in the top row. The preceding picture shows the fixed pile. On the trial board 118 fixed squares plus 170 cleared squares account for 72 four-square pieces. [Original trial recording](trial-long.tar.xz) · [Original control recording](control-long.tar.xz)

Both notebooks used the same seed and received all 2,999 scheduled turns through the public organizer. The gateway recorded zero errors, refusals or drops. The game supplied no numeric score. The ten-minute check used a new 896 × 736 viewport and the same frozen notebooks as the three-minute comparison. Run `python check_long.py` with NumPy, Polars and Pillow to reconstruct the results. Run `python figure.py` with Matplotlib to rebuild the chart. [Game setup](protocol.json) · [Three-minute comparisons](../)
