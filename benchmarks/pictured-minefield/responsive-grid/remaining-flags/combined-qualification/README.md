# Finishing the board that stopped at 17

The new practice notebook combines the unchanged-square reader with the visible hint counter and pressed flag button. The previous notebook opened 17 safe squares on the 459-pixel board. From the same opening picture the new one opened all 80, placed all 20 flags and displayed **YOU WIN! at 51.7 seconds**. On the first 447-pixel game both finished with 70 safe squares, three flags and no win heading. Both pairs delivered all 299 turns and 1,200 frames per player. [Winning picture](linux-459-win.jpg) · [Fresh board](linux-447-finish.jpg) · [Registered criteria](registration.md)

On five earlier Linux recordings the candidate reproduced all 1,495 controls, including four wins and one shared opening-click loss. These five checks replayed the original cameras. The two pairs above ran directly in the organizer. The release and candidate also matched all 596 decisions and pictures in the four standard 30-second games. Flat and nested notebook saves produced the expected Parquet. The package and installed source passed all 628 tests. [Qualification results](qualification-results.json) · [Five replay comparisons](five-originals.json) · [Native board F](https://github.com/lucronn/sdcp/actions/runs/51148025147) · [Fresh board L](https://github.com/lucronn/sdcp/actions/runs/51148029272) · [Stock, tests and saves](https://github.com/lucronn/sdcp/actions/runs/51148033780)

Download the [notebook, rebuildable source and both original evidence archives](https://github.com/lucronn/sdcp/releases/tag/combined-minefield-reader). To reproduce the board and stock results, extract the board pair and stock archives into separate directories. Run the command below from this directory with the practice Python environment. The earlier notebook's archived games remain available in the [six-board release](https://github.com/lucronn/sdcp/releases/tag/cached-minefield-tiles). [Asset sizes and hashes](release-assets.json) · [Selection receipt](selection.json)

```sh
python qualification.py /path/to/board-pairs /path/to/stock --check qualification-results.json
```
