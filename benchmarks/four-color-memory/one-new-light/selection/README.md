# The same player on two Ubuntu boards

On Ubuntu, two different Simon games flashed a single new pad per round. The player had to remember every earlier pad and click the whole sequence. The previous download pressed Start and stayed at Level 1 in both games. The revised download reached **Level 8 on both**, repeating its Mac result. The player received the same investigator-written rule and keyboard-start instructions on both operating systems. [Watch round four in both games](../../../../media/practice-demos/one-new-light/ubuntu-two-authors.mp4) · [Criteria frozen before the Ubuntu run](registration.md)

| In 30 seconds | Previous player on Ubuntu | New player on Ubuntu | New player on Mac |
| --- | ---: | ---: | ---: |
| Fresh sequence | 0 completed rounds | 7 | 7 |
| Second author's board | 0 completed rounds | 7 | 7 |

## Why the coordinates differ

The player finds the four pads from the opening picture and remembers which pad flashed. Among **64 acknowledged clicks** on each host, **57 used different coordinates** across Mac and Ubuntu. All 64 landed on the same pads in the same order. On the second author's board the independently measured bottom-left center was at (346, 342) on Mac and (344, 335) on Ubuntu. The player's first click landed at (345, 339) and (345, 333), respectively. The two hosts used the same viewport and game seed for each pair. [Per-round clicks and native positions](qualification.json)

Each Ubuntu run delivered all 596 pictures and all 149 decisions. The Ubuntu scorer used original full-resolution pictures, independently located the pad interiors, checked accepted click receipts and required two consecutive pictures of the next level. On the fresh board the player had already clicked eight correct pads in round eight when time ran out. The second author's board had a final click request with no following receipt. Seven levels advanced in each recording. Some Linux headings have more than one JPEG rendering. The sheet below includes each distinct crop used in the count.

![Every distinct Linux level heading from both original games](linux-counters.png)

The two Ubuntu boards were already known from the Mac experiment. This tests portability of the frozen player and the published installation. The organizer's 32-game evaluation uses a separate scoring entry. [Original Mac comparison and code change](../) · [Ubuntu workflow and job logs](https://github.com/lucronn/sdcp/actions/runs/51649324998)

## Selected for contest practice

I selected the incremental memory notebook after rebuilding both downloads and checking their normal practice behavior. On each host the previous and new notebook matched on all **596 moves and 596 decision-time pictures** in the four standard games. Both Ubuntu save layouts executed all 26 cells, compiled the six expected helpers and produced the ordinary placeholder. The earlier full-sequence game on Mac also reproduced all 299 moves and 1,196 camera frames. [Selected notebook](https://github.com/lucronn/sdcp/releases/download/one-new-light/sdcp-contest.ipynb) · [Qualification results](qualification.json)

## The notebook Kaggle returned

Kaggle completed private version 1 on an offline CPU with the competition data attached. It preserved all 26 cell sources and produced all six Linux helpers and the organizer's ordinary save placeholder. On the Mac, its returned notebook matched the public notebook on all 596 controls, 596 decision-time pictures and four displayed results.

The stricter timestamp comparison found a difference. In the 30-second Blarglike game, the organizer acknowledged six keypresses and three skips one game frame later. All 148 available receipts were accepted. The score stayed at 20. I then played Blarglike three times on the same Mac in the announced order. The original notebook, the Kaggle copy and the original again produced the same 149 moves, the same 596 camera frames and 20 points on each run. One receipt in the first original run differed by 50 ms from the other two. The Kaggle copy and the second original matched on every receipt. [Timing check and announced repeat order](https://github.com/lucronn/sdcp/issues/207#issuecomment-8043573489) · [Frame-by-frame comparisons](qualification.json)

## Reproduce the qualification

From this directory, download the release assets with GitHub CLI. The archives contain both entrants' cameras, moves, SDK records and score pictures. The additional Ubuntu and Kaggle archive contains the two Linux saves, hosted evidence and three Blarglike timing repeats. Its size and SHA-256 are in [archive.json](archive.json). Use Python with Pillow, PyArrow and Polars for the verifier, and FFmpeg for the film.

```sh
work=$(mktemp -d)
mkdir -p "$work/downloads" "$work/mac-games" "$work/mac-stock"
gh release download one-new-light -R lucronn/sdcp --dir "$work/downloads"
for name in development fresh transfer wheel; do
  tar -xf "$work/downloads/$name.tar.xz" -C "$work/mac-games"
done
tar -xf "$work/downloads/stock-comparison.tar.xz" -C "$work/mac-stock"
tar -xf "$work/downloads/ubuntu-and-kaggle.tar.xz" -C "$work"
python qualify.py "$work" "$work/downloads/sdcp-contest.ipynb"
python headings.py "$work/linux-games" "$work/linux-counters.png" --check-labels
python film.py "$work/linux-games" "$work/ubuntu-two-authors.mp4"
```

[Public notebooks and original records](https://github.com/lucronn/sdcp/releases/tag/one-new-light) · [Frozen Ubuntu workflow](https://github.com/lucronn/sdcp/blob/ec2eff37/.github/workflows/one-new-light.yml)
