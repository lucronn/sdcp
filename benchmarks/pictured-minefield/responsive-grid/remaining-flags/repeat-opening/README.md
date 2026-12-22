# Checking the second opening picture

All five archived games delivered the same JPEG on the first two turns. The first-numbered-grid notebook redrew its interpretation of all 100 covered squares before clicking. The combined reader waits for the second turn, compares the incoming picture bytes and reported dimensions, and reuses its opening reading when both match. It measures a changed picture normally. [Source change](reader.patch) · [Registered comparison](registration.md)

All **621 tests** passed from the rebuilt notebook's source. The player reproduced the pictured board, footer and moves on all **1,494 archived turns**. In seven alternating Mac pairs, median decision CPU through the first numbered grid fell from **64.0 to 40.2 milliseconds** against the original flag-count player. Both the square-reuse and opening changes are included in this comparison. The native test measures the two effects separately. [Original camera replay](replay-check.json) · [Mac samples](mac-combined.json)

Both Ubuntu players won at 51.7 game seconds and received all 299 turns. Across seven cold pairs, median CPU through the first numbered grid fell from **309.6 to 252.7 ms**, an 18.4% saving against the registered 20% target. Comparing the changed-square reader alone with the added opening shortcut gave a 5.7% saving. The opening shortcut stays experimental. [Native samples and game](native-wide.json) · [Original recording](https://github.com/lucronn/sdcp/actions/runs/51139949445)

Both notebook save layouts passed on Ubuntu. The experimental player matched the selected notebook on all 596 controls and decision pictures across the four standard 30-second games. [Short compatibility run](direct-stock.json)
