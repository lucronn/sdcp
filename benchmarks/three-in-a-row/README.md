# Playing a new opponent from the visible board

The released contest notebook stayed on the setup screen in both games. The candidate read the start button, located the nine squares, recognized X and O, and chose a legal move from the board after each computer reply. It won both first rounds on the original game's default medium difficulty.

| First round | Released notebook | Candidate | Winning move |
| --- | --- | --- | --- |
| Wide, 960 × 800 | Skipped all 99 turns | Won with four Xs down the left column | 5.6 game seconds |
| Narrow, 440 × 760 | Skipped all 99 turns | Won with three Xs on a diagonal | 4.6 game seconds |

[Watch both games side by side](board-play.mp4) · [Read the receipts and outcomes](results.json) · [Download the original pictures and input receipts](camera.tar.zst) · [Public experiment](https://github.com/lucronn/sdcp/issues/136)

Both players received the organizer's JPEG pictures and the same short written rules. The game name and genre were withheld. The candidate selected each move by looking ahead on the currently visible three-by-three board. The two opponents chose different replies, and the candidate finished using different squares. All four games ran for 20 game seconds, drew 400 frames and received all 99 replies. The video shows the first eight seconds of each matched pair in real time.

These are two local practice rounds on an independently authored game. The win comes from the game's pictured result and scoreboard. The organizer supplied no numeric board score. [Original game and MIT license](https://github.com/ramazancetinkaya/tictactoe/tree/df1837f5bd76d963f95328644b832daffd602895) · [Protocol and original CDN control](registration.md) · [Frozen notebook identities](builds.json) · [Candidate frozen before the narrow game](https://github.com/lucronn/sdcp/issues/136#issuecomment-7957163079)

The full ten-minute rehearsal passed for Off Line and Cavebots. The maze ended at 508.05 game seconds and the space game at 567.7. [Four-game clocks and original files](stock-clock/)

## Check the result

Extract the original cameras and check every decision, input acknowledgement, move and final pictured score. The transcriptions in `judgments.json` were read from the original camera independently of the player's board reader. Each final panel says “YOU WON!”, with X 1, ties 0, CPU 0.

```sh
mkdir originals
zstd -dc camera.tar.zst | tar -xf - -C originals
python3 check_board.py originals > recomputed.json
diff results.json recomputed.json
```

The archive includes the first CDN control and a development probe that never got past the menu. Both used all 99 turns. The four matched runs use a local copy of the game’s exact icon stylesheet and fonts. The original game script and the organizer are untouched. The wide run informed development. The narrow game was opened after the notebook hash was published.

I released the candidate after it passed all **583 source tests**, both notebook save layouts and the four standard 30-second games on Linux. Both notebooks saw the same 596 decision pictures, issued the same 596 controls and got the same four scores. The installed notebook rebuilt byte for byte. [Notebook and original Linux evidence](https://github.com/lucronn/sdcp/releases/tag/pictured-three-in-a-row) · [Four-game comparison](compatibility.json) · [Selection](selection.json). [Linux verification](https://github.com/lucronn/sdcp/actions/runs/51098919607) · [Build from the previous release](verify_build.py) · [Player changes](player.patch)

To check the short stock games and both notebook saves, download `stock-and-saves.tar.zst` from the release, unpack it and run `python check_compatibility.py PATH_TO_EXTRACTED_FILES`. Compare the output to `compatibility.json`. The checker uses Polars to read the organizer's saved scores. [Release file hashes](release-assets.json)
