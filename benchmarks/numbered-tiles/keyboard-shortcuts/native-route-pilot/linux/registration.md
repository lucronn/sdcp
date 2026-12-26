# Qualify the frozen 4×4 puzzle candidate on native Linux

Both participants start from the same pictured board in independent organizer processes. Each game lasts 90 seconds and uses only the keyboard instructions. A separate solved reference supplies the evaluator's labels.

| Board | Arrow convention | First player |
| --- | --- | --- |
| 982643 · known, 63 versus 43 on Mac | Gap | Selected |
| 368159 · previously unmeasured | Tile | Candidate |
| 847321 · previously unmeasured | Gap | Selected |

Require the known 63-to-43 result, at least one reduction in verified slides on the two fresh boards, and no increase on either. A faster route must finish sooner, and a tie can differ by at most one 0.2-second decision. Require a stable solved board, 449 decisions, 1,796 camera frames and 448 clean observed receipts for each player. Keep every first attempt, including an incomplete clock.

Rebuild the frozen package with all 941 tests. Replay the candidate’s original 449 decisions on each Linux board and verify that the compiled x86-64 puzzle library was mapped. Compare each host’s four starter games to the preceding release, and execute both Linux notebook save layouts. If the checks pass, verify the normal selected download from an empty registry. Otherwise keep the existing selection.

Selected notebook `5f1ab4ace77f53cfbe8dffef6af4a0268d9b8832f868a58e4b42845aa3706f52`. Candidate notebook `f3bfb35ec727219c5dfb651bfd1536157e97ad18ee812b506cd0f0ab6ee40483`. [Mac pilot and frozen source](https://github.com/lucronn/sdcp/tree/a595dac73029dece2f5f424d2f961139b025ae06/benchmarks/numbered-tiles/keyboard-shortcuts/native-route-pilot).
