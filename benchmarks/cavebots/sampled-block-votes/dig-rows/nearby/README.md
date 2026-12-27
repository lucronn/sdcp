# Reading a nearby dig

The player measures the distance between its last confirmed excavation and the current block. Within three block widths, it keeps board rows while checking the dig. Beyond that distance it reads only the requested evidence first. Either path can still use the board if the dig completes. The distance selects the JPEG read. The same inventory, target and notice decide what happened. [Frozen rule](protocol.md) · [Reader patch](reader.patch) · [Watch 23 actual checks](https://lucronn.github.io/sdcp/#replay-8ce9a7388d5e510f)

| Mac 90-second recording | Eligible digs | Old → trial decoder calls on those digs | Decision CPU saved vs. selected | Decision CPU saved vs. purchase experiment |
| --- | ---: | ---: | ---: | ---: |
| July | 63 | 76 → 64 | 5.69% | 2.49% |
| November | 74 | 84 → 74 | 5.25% | 2.17% |
| August, independent check | 65 | 73 → 67 | 2.44% | −0.04% |

The comparison checked the current target, notice and inventory against a full normalized picture on all 202 eligible digs. Every requested board and all 1,347 moves matched the original recordings. Both registered Mac timing maps passed. The August median was effectively tied with the purchase experiment. All 994 installed tests passed. [All paired clocks, boards and crops](mac-comparison.json) · [Installed suite](mac-tests.txt) · [Ubuntu run](https://github.com/lucronn/sdcp/actions/runs/52034708259)
