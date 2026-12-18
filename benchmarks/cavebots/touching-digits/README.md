# When the counter says 57

The game drew 5 and 7 with one shared stroke. The previous reader returned an empty value, and the robot stood still with 57 stone. The revised reader tries cutting a wide shape in two. Both halves must look like known digits, and every plausible cut must give the same number.

| Original game image | Previous reader | Revised reader |
| --- | --- | --- |
| ![Stone counter showing 57](labels/002-original.png) | Unknown | 57 |
| ![Energy counter showing 85](labels/001-original.png) | 6 | Unknown |

Across 971 archived screens, the change affected 11 of 2,913 resource readings. Four showed the same 57 and seven showed the same 85. On 53 hand-labeled examples the number of correct reads rose from 46 to 47, wrong reads fell from three to two, and four stayed unknown in each version. Both remaining errors read 26 iron as 25. A separate 16-label Linux set stayed at 14 correct. Among 24 constructed wide pairs, the reader got 13 right and declined 11. A narrow, artificially joined 11 still looks like 0 to the original single-digit path.

Run `python3 benchmarks/cavebots/touching-digits/verify_labels.py` with Pillow installed to check the source pictures, labels, masks and constructed pairs. The four notebooks and the rule for choosing one were frozen before the new runs. A candidate needs more verified digs, at least as many buildings, and a pictured success after its own previous notebook stopped acting. [Frozen notebook hashes](notebooks.json) · [Experiment issue](https://github.com/lucronn/sdcp/issues/8)
