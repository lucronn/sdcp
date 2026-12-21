# The card release on a Linux browser

Both notebooks found all five pairs on all three shuffles and clicked the same cards in the same order. The new release finished **1.4 seconds sooner** on each repeat. On the unseen shuffle it finished in **41.9 seconds**, down from 43.5.

| Shuffle | Notebook | Board clicks | Pairs seen | Return to chooser | Clean replies |
| --- | --- | ---: | ---: | ---: | ---: |
| First repeat | Previous | 16 | 5 / 5 | 44.1 s | 299 / 299 |
| First repeat | Current | 16 | 5 / 5 | 42.7 s | 299 / 299 |
| Second repeat | Previous | 14 | 5 / 5 | 37.9 s | 299 / 299 |
| Second repeat | Current | 14 | 5 / 5 | 36.5 s | 299 / 299 |
| Previously unseen | Previous | 16 | 5 / 5 | 43.5 s | 299 / 299 |
| Previously unseen | Current | 16 | 5 / 5 | 41.9 s | 299 / 299 |

The release met the registered Linux criteria on all three shuffles. Replaying the original pictures through the same notebooks reproduced all 1,794 decisions. Across the four games previously played on Mac, 1,196 of 1,196 Linux controls matched at the same game time. At those times, 0 of the delivered JPEGs matched byte for byte.

Finish time is the game clock reading when the deck chooser returns. A credited pair needs matching prints and two consecutive pictures showing both 120 × 120 card squares empty. The organizer left the raw scores empty and saved 0.0 for each game. The pair counts come from its recorded pictures.

[Watch previous and current side by side](linux-shuffles.mp4) · [Six scorecards and picture hashes](results.json) · [Notebook replay](replays.json) · [Registered comparison](https://github.com/lucronn/sdcp/issues/91#issuecomment-7930026330) · [Original hosted games](https://github.com/lucronn/sdcp/actions/runs/50923773125)

## Reproduce the comparison

[Download the original camera and input records](https://github.com/lucronn/sdcp/releases/download/hosted-card-shuffles-evidence/linux-card-shuffles.tar.gz). The archive is 41,440,129 bytes. Its SHA-256 is `e6128a1fb8d8b64705b246d4d58f076858a0bcc7b785a1848510d192be48927b`. The captures include the organizer files, original decision pictures and acknowledged controls. Previous and current each got the same one-minute budget on a given shuffle.

From this directory in the public checkout, use Python 3.12, Pillow, NumPy, Polars and FFmpeg.

```sh
gh release download hosted-card-shuffles-evidence -R lucronn/sdcp -p linux-card-shuffles.tar.gz
mkdir captures
tar -xzf linux-card-shuffles.tar.gz -C captures
python score.py captures
python movie.py captures
```

To reproduce the notebooks’ decisions, run `python replay.py captures PATH_TO_SDK PREVIOUS.ipynb CURRENT.ipynb` with the organizer SDK and the two pinned downloads. The script checks their hashes before compiling the native helpers. [Previous notebook](https://github.com/lucronn/sdcp/releases/tag/pictured-tetris-input-timing) · [Current notebook](https://github.com/lucronn/sdcp/releases/tag/moving-card-prints) · [Mac comparison](../)

Daniel and Bence A. Tóth made the game. Card icons by Delapouite and Lorc are used under CC BY 3.0. [Game and artist credits](https://github.com/bence-toth/daniel-memory-game/tree/374eda83f4c743aa7d18e57ad78b4271e7ebafab#license) · [Artwork license](https://creativecommons.org/licenses/by/3.0/)
