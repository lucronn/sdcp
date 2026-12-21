# Two animated 2048 boards on Linux

I downloaded the released contest notebook and ran it on two separate Ubuntu machines. Each machine ran the original browser game for twelve game minutes with the tile animations and bundled fonts enabled. The notebook reached the **2,048 tile on both boards**. The win messages appeared at 9:47.65 and 9:01.85 on the game clocks. [Watch both games on one clock](two-linux-boards.mp4) · [Hosted game jobs](https://github.com/lucronn/sdcp/actions/runs/50875922334)

| | Mac comparison board | Fresh board |
|---|---:|---:|
| Seed | 3685263575 | 1107642652 |
| Score near six minutes | 11,440 | 11,672 |
| Final pictured score | 22,044 | 20,548 |
| End message | You win! | You win! |
| First verified end lettering | 9:47.65 | 9:01.85 |
| Largest tile on a readable board | 2,048 | 2,048 |
| Arrow receipts / arrows sent | 1,114 / 1,114 | 1,036 / 1,036 |
| Applied / scheduled replies | 3,599 / 3,599 | 3,599 / 3,599 |
| Replies reproduced from the start | 3,599 | 3,599 |
| Original camera frames retained | 14,396 | 14,396 |
| Organizer raw / Parquet score | null / 0.0 | null / 0.0 |
| Missed / late / dropped replies | 0 / 0 / 0 | 0 / 0 / 0 |

The comparison opening matched the Mac opening, and the two Linux openings differed. The Mac player came from an earlier notebook release. [Earlier Mac game](../early-turns/full-board/)

The first automated check confirmed one of the four checkpoint scores. I checked the original JPEGs and read SCORE and BEST separately with Apple Vision. Both counters agreed at all four checkpoints. The six-minute picture was taken at 5:59.80 in each game. [Four original score pictures](score-pictures.png) · [Digit readings and source hashes](score-review.json)

A win requires the lettering in two successive original pictures. The organizer supplied no numeric raw score for this external practice game and wrote 0.0 to its Parquet file. [Registered game checks](https://github.com/lucronn/sdcp/issues/70#issuecomment-7923246335) · [Frozen release, game and SDK identities](sources.json)

- [Mac comparison board scorecard](comparison/result.json) · [Original checkpoint pictures](comparison/evidence/) · [File verification](comparison/archive.json)
- [Fresh board scorecard](fresh/result.json) · [Original checkpoint pictures](fresh/evidence/) · [File verification](fresh/archive.json)

## Full recordings

The full downloads are **58.9% and 59.1% smaller** than the original gzip archives. Files are arranged in the order the camera first saw each picture. A standard decoder reproduced every original regular file path, byte length and SHA-256. [Registered 60% size limit](https://github.com/lucronn/sdcp/issues/70#issuecomment-7923293364)

| Game | First gzip | Verified Zstandard | Smaller by | Files verified | Unique original JPEGs |
|---|---:|---:|---:|---:|---:|
| Mac comparison board | 329.6 MiB | 135.5 MiB | 58.9% | 10,497 | 10,461 |
| Fresh board | 305.2 MiB | 124.7 MiB | 59.1% | 9,699 | 9,664 |

Download each complete game separately. [Mac comparison board](https://github.com/lucronn/sdcp/releases/download/animated-2048-linux-two-boards/comparison.tar.zst), [Fresh board](https://github.com/lucronn/sdcp/releases/download/animated-2048-linux-two-boards/fresh.tar.zst). [Checksums](https://github.com/lucronn/sdcp/releases/download/animated-2048-linux-two-boards/SHA256SUMS)

Verify with `sha256sum -c SHA256SUMS`. Extract a game in its own empty directory with `zstd -dc ../comparison.tar.zst | tar xf -`. Each download includes the original pictures, input and reply history, gateway output, organizer scores and analysis.

## Replay and verification

The 47-second film shows both original game cameras at 16× speed with a two-second finish. I checked all 940 source-picture references and compared 18 decoded video panels with their source JPEGs. [Film check](film-check.json) · [Source frame times and hashes](film-frames.json)

The notebook received the anonymous practice brief, camera pictures and input acknowledgments. It had one decision every 200 ms. To repeat the compact checks, install the packages pinned in the [scorecard workflow](../../../.github/workflows/verify-linux-2048-scorecards.yml) and run `python verify_scorecards.py` and `python review_scores.py` from this directory. On macOS, `python review_scores.py --read-with-vision` repeats the independent character recognition on all eight printed numbers. To verify the film from the two extracted archives, run `python verify_film.py /path/to/comparison /path/to/fresh` with FFmpeg installed.
