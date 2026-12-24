# Four colors from two strips of the game camera

At Level 17 the board is still flashing, but the player already knows where the four pads are. The earlier reader rebuilt a picture 123 rows high whenever the JPEG changed. The revision asks the same JPEG library for the two strips crossing those four points. In this round they contain ten rows in total. The 13-second comparison shows the actual RGB rows returned on the right. Gray covers the rows outside the request. [Watch the same round through both readers](https://lucronn.github.io/sdcp/#replay-e503c036f2ccf016) · [Read the code change](reader.patch)

The original JPEG still arrives in full. The decoder can pass over compressed data and process boundary rows internally. The count here measures the RGB rows it returns to the player. The full reader still finds the board at startup. When two or more sampled pads appear to change at once, it inspects the full picture for a board move. It also takes the full path when the native helper, JPEG format or geometry cannot support the partial read. The same bilinear filter and color conversions are applied at the same points. [Edge, texture and fallback tests](test_registered_samples.py) · [Installed notebook suite](installed-tests.txt)

## Full player CPU on the same two-minute recordings

Each run replayed 2,396 camera frames over 599 ordinary notebook callbacks. The notebook received the recorded observations and acknowledgments for its preceding actions. Its 599 decisions matched the originals. All 2,394 sample requests matched the previous reader in timestamp, phase, coordinates and color values in both modes on both hosts. Two camera frames arrived before the first click was acknowledged and did not request a sample. Seven fresh processes per notebook alternated order. Times are medians of total thread CPU inside the player during the two-minute game. All four comparisons met the predeclared 15% target. [Mac Easy](cpu-mac-easy.json) · [Mac Hard](cpu-mac-hard.json) · [Ubuntu Easy](cpu-ubuntu-easy.json) · [Ubuntu Hard](cpu-ubuntu-hard.json)

| Host | Recording | Earlier | Revised | CPU saved |
| --- | --- | ---: | ---: | ---: |
| Mac | Easy | 733 ms | 446 ms | 39% |
| Mac | Hard | 339 ms | 212 ms | 37% |
| Ubuntu | Easy | 1,376 ms | 643 ms | 53% |
| Ubuntu | Hard | 630 ms | 322 ms | 49% |

In Easy, the previous notebook rebuilt 1,129 full thumbnails. The revision rebuilt two and requested 1,128 sets of rows. In Hard the counts were 492 full thumbnails versus two full thumbnails and 491 partial reads. In each game one partial read detected the board movement and triggered a full lookup on the same picture. In five other recorded episodes, including two independent authors’ games and an ambiguous pattern, both notebooks also matched all 745 original decisions and every color reading. [All five comparisons](other-boards.json) · [Replay and instrumentation](replay.py)

## Fresh organizer games

The ordinary organizer ran the April layout on Mac and Ubuntu. All eight runs returned all 149 decisions and delivered all 596 pictures. The final column measures the organizer’s full reply time on turns containing a changed picture after the opening. This clock includes delivery overhead. [Mac camera and input receipts](fresh-mac.json) · [Ubuntu camera and input receipts](fresh-ubuntu.json) · [Native Ubuntu comparison](https://github.com/lucronn/sdcp/actions/runs/51666424847)

| Host | Mode | Confirmed rounds, earlier → revised | Median live reply on changed pictures |
| --- | --- | ---: | ---: |
| Mac | Easy | 6 → 6 | 4.33 → 3.72 ms |
| Mac | Hard | 7 → 7 | 3.58 → 3.34 ms |
| Ubuntu | Easy | 6 → 6 | 6.48 → 4.21 ms |
| Ubuntu | Hard | 7 → 7 | 3.87 → 3.20 ms |

Across four other standard organizer games on Mac, 596 of 596 controls and 596 of 596 decision pictures matched. This build remains an experimental download. [Standard circuit](standard-mac.json) · [Original archive checksums](archives.json) · [Tracked result](https://github.com/lucronn/sdcp/issues/213)

## Reproduce

The experimental release includes the notebook and its source. The parent release contains the two original two-minute Ubuntu archives. Extract the old and new sources into separate directories and build their six native helpers using the notebook’s `native-helpers` cell, or use the installed directories from the package builder. Extract each timing archive and pass its `november-easy-trial` or `november-hard-trial` directory to the replay. The replay checks the source hashes, consecutive ticks and recorded controls before reporting time. [Experimental release](https://github.com/lucronn/sdcp/releases/tag/four-sampled-colors) · [Original Easy recording](https://github.com/lucronn/sdcp/releases/download/painted-pad-interiors/ubuntu-endurance-easy.tar.xz) · [Original Hard recording](https://github.com/lucronn/sdcp/releases/download/painted-pad-interiors/ubuntu-endurance-hard.tar.xz) · [Frozen protocol](registration.md)

```sh
python package.py PARENT_SOURCE.tar.gz ORGANIZER_KIT OUTPUT
python replay.py --compare PREVIOUS_SOURCE OUTPUT/installed ORGANIZER_KIT RECORDING --output measured.json
python verify.py --archives DIRECTORY_WITH_FIVE_RELEASE_ARCHIVES
```
