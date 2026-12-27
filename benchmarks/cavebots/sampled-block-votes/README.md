# Reading the same five colors again

Cavebots sends a new picture every turn. To read its board, the contest notebook samples five colors on each of 336 blocks. The trial keeps the last 512 distinct five-color groups and the answers they produced. A hit still requires all 15 RGB bytes in their original order. The full-size reference reader agreed on every surveyed square, including the empty ones. [See the game and its block readings](https://lucronn.github.io/sdcp/#replay-142fdb09917bfc29) · [Reader change](reader.patch) · [Test conditions](protocol.md)

At **10.6 seconds** on a fresh Mac map, 308 blocks reused an answer and 28 required a calculation. Both players took the same actions, dug 14 verified blocks, and paid for one building. Their 896 original pictures and all 223 input receipts available on the next turn matched. The game was still in battle at the end of the 45-second practice round, with 44 seconds of continuous battle on camera. [Fresh game comparison](mac-live.json) · [Every survey from that game](surveys.json)

| Recorded Mac map | Surveys | Readings reused | Complete decision CPU saved | Faster pairs |
| --- | ---: | ---: | ---: | ---: |
| July | 84 | 26,758 of 28,224 | 2.17% | 8 of 8 |
| November | 88 | 27,742 of 29,568 | 2.17% | 8 of 8 |

Both 90-second recordings reproduced all 449 original controls. The percentages compare complete player steps in eight alternating pairs per map. The Mac missed the registered 3% threshold on each board. The installed trial passed 987 tests. [Paired clocks and p95 values](mac-timing.json) · [Installed tests](mac-tests.txt) · [Linux run](https://github.com/lucronn/sdcp/actions/runs/52031480861) · [Issue 292](https://github.com/lucronn/sdcp/issues/292)
