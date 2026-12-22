# Remembering seven flashes

The previous notebook scored 0 on all three boards. The new player repeated a 7-flash sequence on each board in 30 seconds. On the third seed, the player watched **blue, yellow, blue, green, red, red, yellow**. The organizer applied the same colors in the same order. The center showed **7** at **29.20 game seconds**. [Watch the fresh board](sequence-memory.mp4#t=7) · [Compare the scores](sequence-memory.mp4#t=15)

| Board | Highest pictured counter, previous → trial | Second-round cues | First pictured 2 | Replies, previous / trial |
| --- | ---: | --- | ---: | ---: |
| A | 0 → 7 | blue, blue | 5.20 s | 149 / 149 |
| B | 0 → 7 | yellow, green | 5.20 s | 149 / 149 |
| C | 0 → 7 | blue, yellow | 5.20 s | 149 / 149 |

The public organizer runs Sergio Soriano’s original game. Both notebooks receive a test-authored brief naming the yellow start pad. The player sees the same JPEGs and normal input tools as any entrant. It finds the four colors on the screen and learns their bright and dark levels. It treats two flashes separated by darkness as two cues, even when the color repeats. After each click, it checks the organizer receipt and waits for the pad’s visible response to finish. It then reads the next sequence. It stops sending clicks if a camera frame is missing during play or if the next sequence starts differently. [Notebook change](sequence.patch) · [Source tests](test_flash_sequence.py) · [Original game](https://github.com/sergiss/simon/tree/c617a162eef46b5817b7e7ed59f50ae7aefe4fab) · [Upstream license](../upstream-LICENSE)

All six 30-second games ran through Chromium on native Ubuntu x86-64. Each pair used the same seed, opening pictures and brief. C was first played after the builds were frozen. An independent check transcribed the photographed center digit, read four board locations, and compared the shown order with the accepted clicks. A counter requires two consecutive agreeing camera frames. **21 rounds** had both the full matching sequence and the pictured counter. The verifier also replays all 894 original decisions. The organizer returned no raw score for these external practice games. [Scorecards](results.json) · [Counter transcriptions](counter-readings.png) · [Frozen criteria](registration.md) · [Native games](https://github.com/lucronn/sdcp/actions/runs/51060790731)

## Four stock games

I released the sequence player after all 596 stock controls and all 596 stock decision pictures matched. Both notebooks played a continuous July 23 circuit in the ordinary organizer. Each game had 30 game seconds. The Cavebots value is a pictured lower bound in seconds. The other entries are the game’s pictured points or dollars. [Controls, photographed outcomes and organizer rows](results.json) · [Notebook selection](selection.json)

| Game | Pictured result, previous / trial | Identical controls | Identical decision pictures |
| --- | ---: | ---: | ---: |
| off_line | 171 / 171 | 149 | 149 |
| blarglike | 20 / 20 | 149 | 149 |
| cavebots | ≥ 29.0 / ≥ 29.0 | 149 | 149 |
| asteroid_capitalist | 540 / 540 | 149 | 149 |

## Download and reproduce

The release contains the original pictures, accepted input records, Parquet rows and native host logs for all six memory games and all eight stock games. With Python 3.12, a C compiler, libjpeg, patch and zstd, run the following commands from the public repository. The verifier rebuilds both contestants and replays their memory-game decisions. [Release and originals](https://github.com/lucronn/sdcp/releases/tag/pictured-flash-sequences) · [File sizes and checksums](archive.json)

```sh
python -m pip install -r benchmarks/submission-output/public-roster/owned-reader/arm-linux/requirements.txt
python benchmarks/four-color-memory/sequences/verify_release.py /tmp/verify-picture-sequences
```

[Released contest notebook](https://github.com/lucronn/sdcp/releases/download/pictured-flash-sequences/sdcp-contest.ipynb) · [Practice source](https://github.com/lucronn/sdcp/releases/download/pictured-flash-sequences/practice-source.tar.gz) · [Installed suite](installed-tests.txt)
