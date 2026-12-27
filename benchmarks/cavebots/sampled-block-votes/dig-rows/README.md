# One JPEG during a dig

The trial kept the target, notice, inventory and possible board survey in a single read after a delivered excavation. Across two 90-second Cavebots recordings the selected and experimental players produced all 898 original moves. Their 172 surveys matched all 57,792 full-reference block positions. For all 137 eligible dig checks, all three requested rectangles matched the normalized game picture byte for byte. The packaged experiment passed 992 tests. [Actual frames, crops and clocks](mac-comparison.json) · [Frozen conditions](protocol.md) · [Comparison runner](measure.py)

| Mac recording | Checks that needed a board | Decoder calls on eligible checks, old → new | CPU saved vs. selected | CPU saved vs. purchase experiment | p95 decision CPU, purchase → dig |
| --- | ---: | ---: | ---: | ---: | ---: |
| July | 13 / 63 | 76 → 63 | 6.22% | 1.45% | 2.29 → 2.10 ms |
| November | 10 / 74 | 84 → 74 | 1.99% | −1.19% | 3.28 → 2.03 ms |

All 23 second reads disappeared. On 114 other checks the player had prepared board rows it never used. November missed the throughput target, so this version stays unselected. [Reader change](reader.patch) · [Installed suite](mac-tests.txt) · [Issue 293](https://github.com/lucronn/sdcp/issues/293)

The follow-up kept board rows only when the block was within three widths of the last confirmed excavation. It met the timing target on July and November on both Mac and Ubuntu. [Three-block reader and independent August comparison](nearby/)
