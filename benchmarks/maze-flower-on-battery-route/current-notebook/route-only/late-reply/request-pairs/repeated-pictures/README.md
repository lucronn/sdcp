# Reuse a maze reading when the picture repeats

In a 30-second maze recording, 24 of 149 turns repeated the preceding JPEG byte for byte. The practice observer now keeps the most recent picture and its two independent readings. It still checks the incoming action receipt, advances the game clock and updates terrain and score evidence on every turn. The cache belongs to one game and holds at most one JPEG of four MiB. [Reader](practice_maze_picture.py) · [Mac integration](observer.patch) · [VPS integration](linux-observer.patch)

| CPU time to read all 149 pictures | Previous | Revised | Reduction |
| --- | ---: | ---: | ---: |
| Mac | 1.424 s | 1.233 s | **13.4%** |
| VPS | 2.304 s | 1.987 s | **13.8%** |

These are medians from seven paired passes with alternating order. The revised reader was faster in five of seven Mac pairs and all seven VPS pairs. On all 149 turns, both implementations returned the same independent counters, raw board cells, normalized board pixels, receipt-adjusted cells and terrain changes. The HUD-only readings also matched. Both hosts produced identical output digests. [Replay code](bench.py) · [Mac timings](mac-reader.json) · [VPS timings](linux-reader.json) · [Original pictures](https://github.com/lucronn/sdcp/releases/download/maze-last-flower-inputs/maze-last-flower-inputs.tar.xz)

An initial VPS prototype saved 11.8%. Its cache also accepted other immutable image formats. I restricted eligibility to JPEGs and repeated the test before installation. Regression cases cover a changed image, equal bytes in separate objects, a fresh episode, mutable input, a PNG, an oversized picture and a failed decode. [Initial VPS pass](linux-before-jpeg-guard.json) · [Boundary tests](test_practice_maze_picture.py) · [Registered thresholds](protocol.md)

I installed the reader on both the Mac and the Linux VPS. The ordinary suites passed 366 and 306 tests. Each host then played 30 seconds of the July maze with the selected contest notebook. Both answered **149 of 149 decisions**, scored 20 pictured points, and recorded zero errors, refusals or drops. [Verified results](results.json) · [Mac test and game records](mac-installed.tar.gz) · [VPS test and game records](linux-installed.tar.gz)
