# Which flashes count?

I removed the sentence telling the player that each round would show just one new pad. The selected contest notebook started all eight boards and made zero pad clicks. The experimental player can keep two explanations open. A different opening pad rules out a replay of the earlier sequence. A second flash before any click rules out a one-flash presentation. If one matching pad flashes and goes dark, either explanation still fits. The player waits. [Watch the three second rounds together](../../../media/practice-demos/flash-format/which-pattern.mp4) · [Criteria and both notebook hashes frozen before the six comparisons](https://github.com/lucronn/sdcp/commit/14820b001e6d6f7c4453deedb33d51d9a4e79cc7)

| Controlled board, same instructions and opening pixels | Selected rounds completed | Experimental rounds completed | What the second round showed |
| --- | ---: | ---: | --- |
| One addition | 0 | 7 | One different pad. The player clicked the remembered pair. |
| Full replay | 0 | 6 | The first pad, then a second pad. The player waited for both. |
| Ambiguous | 0 | 1 | Only the first pad. The player gave no second-round answer. |

Each run lasted 30 seconds. The player used the organizer’s camera, documented start key and click acknowledgments. It checked that each clicked pad responded and settled before continuing. The scorer separately inspected each full-resolution flash, accepted click and subsequent level heading. Each pair had the same seed and opening image, 596 delivered pictures and 149 decisions. The first two controlled boards used the same hidden sequence. [Original screenshots of every level heading used in scoring](level-headings.jpg) · [Frame numbers, inputs and outcomes](results.json) · [Source changes](player.patch)

## Independent boards

The player completed seven rounds on each fresh board from three authors. On all three, the camera showed one new pad per round. Full-replay transfer to an independently authored board remains unverified, so this notebook stays experimental. On one earlier development seed, the second round showed only the same opening pad and the player waited. [Pinned upstream sources and exact neutral instructions](stage_boards.py) · [All paired camera and receipt downloads](https://github.com/lucronn/sdcp/releases/tag/infer-flash-format)

| Board | Selected | Experimental |
| --- | ---: | ---: |
| Rohinsai4529, development seed | 0 | 7 |
| Ankita15k, development seed | 0 | 1 |
| Rohinsai4529, fresh | 0 | 7 |
| Ankita15k, fresh | 0 | 7 |
| srividya-kuntla, held-out author | 0 | 7 |

The explicitly instructed regression used the previously published seed. Both notebooks completed seven rounds and made all 149 of the same moves. Of 596 delivered pictures, 573 matched byte for byte. All 829 installed tests passed. These are Mac organizer practice runs. The selected contest download remains [one-new-light](https://github.com/lucronn/sdcp/releases/tag/one-new-light). [Regression result](regression.json) · [Notebook and source hashes](package.json)

## Reproduce

Extract the [camera archives](https://github.com/lucronn/sdcp/releases/tag/infer-flash-format) into one directory and run `python measure.py /path/to/records` here with Pillow. Use `python film.py /path/to/records /tmp/which-pattern.mp4` to render the comparison. The regression needs `transfer-trial` from the earlier [one-new-light transfer archive](https://github.com/lucronn/sdcp/releases/download/one-new-light/transfer.tar.xz) and `explicit-trial` from this experiment. Pass those directories in order to `regression.py`. [Camera archive digests](archives.json) · [Six regression tests for inference and abstention](test_observed_pattern.py) · [Public issue](https://github.com/lucronn/sdcp/issues/208)
