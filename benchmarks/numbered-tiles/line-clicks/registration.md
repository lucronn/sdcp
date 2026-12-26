# Count clicks in Fifteen

Compare the published numbered-tile-arrow-direction notebook with a frozen trial on the original upstream Fifteen browser game. The brief explains that clicking a tile in the gap's row or column moves every tile between them. Both players see the same brief and the same shuffle. The scoring program checks the resulting numbered boards independently using the organizer pictures and click receipts.

- Clock challenge. Use the previous study's 4×4 seed 732851 with a 20-game-second clock. Count a win only when the sorted board is visible before the end.
- Fresh boards. Use 3×3 seed 960721 and 4×4 seed 274913 with 40 game seconds each. Require two trial wins, at least 15% fewer clicks in total than the previous notebook and no unexplained board changes.
- Route ablation. Count clicks after combining straight strokes of the old solution and provide a whole-click route starting from the same board. Report whether search saves additional clicks on any registered board.
- Compatibility. Replay the original arrow and plain-click recordings with identical organizer requests. Keep both original routes and pictures, including failed games.

The trial must be frozen before opening either fresh board for its player. The outcome is an experimental practice measurement. [Upstream Fifteen controls](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/doc/fifteen.html) · [Parent notebook](https://github.com/lucronn/sdcp/releases/tag/numbered-tile-arrow-direction)
