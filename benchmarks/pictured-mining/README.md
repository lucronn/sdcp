# Two generators from rewritten instructions

I changed “hover” to “point at” in one version of the Cavebots instructions and “rest the pointer” in another. The previous notebook entered the mine but never paid for a generator. The revision excavated **12 blocks and bought two generators** in each run. Both players survived the same **29 observable seconds** of each 30-second game. [Watch the comparison](https://lucronn.github.io/sdcp/#milestone-two-generators-from-rewritten-instructions)

| Host and instructions | Excavations, previous → revised | Generators, previous → revised | Observed survival, previous → revised | Replies per player |
| --- | ---: | ---: | ---: | ---: |
| Mac, first wording | 0 → 12 | 0 → 2 | 29 → 29 s | 149/149 |
| Mac, second wording | 0 → 12 | 0 → 2 | 29 → 29 s | 149/149 |
| Linux x86-64, second wording | 0 → 12 | 0 → 2 | 29 → 29 s | 149/149 |

At 12.8 seconds the menu offered a generator for one iron and six stone. The revised player pressed Q. At 13.2 seconds the game showed a generator and a stone balance of zero. The next generator took the balance from ten to four at 22.6 seconds. The scorer checks the pictured offer, the acknowledged input and the exact debit. To count an excavation it checks the click, a change to that block and a corroborated increase in stone. [Six scorecards and purchase records](results.json) · [Native Linux games](https://github.com/lucronn/sdcp/actions/runs/50958676035)

## What changed

The notebook used to look for several literal words in the instructions. It now reads which button excavates a block and which keys buy something at a site. With rewritten instructions it checks for the cave menu or resource display before handing control to its mining policy. Both wordings left the public game, its controls and its assets intact. The organizer withheld the game’s name from the participant. [Exact control descriptions](cases.json) · [Participant change](agent.py.patch) · [Criteria registered before play](https://github.com/lucronn/sdcp/issues/110)

On Mac the two wordings led each notebook to the same 149 controls. The revised player saw 567 of 596 identical game pictures across the two seeds. These runs exercise language changes on a similar opening. Neither notebook died during the short comparison. The practice organizer supplied no raw score and saved 0.0 in each game. [Results](results.json)

The revision rejected 32 distinct pictures from four unrelated games under each cave brief. It also rejected four incompatible descriptions over a genuine cave menu, including one that bound the construction keys to scrolling. [Negative controls](negative.json)

## Release and verification

I selected this notebook after it matched the previous one on all 596 controls, decision pictures and observed scores in the four standard games. The rebuilt package repeated all 149 controls and 596 camera pictures of the second mining run. Both the packaged and installed source passed 531 tests. [Four-game results](stock.json) · [Packaged repeat](packaged-repeat.json) · [Installed tests](installed-tests.txt) · [Selection record](selection.json) · [Download the notebook](https://github.com/lucronn/sdcp/releases/tag/pictured-mining-controls)

The 55.4 MB archive contains seven runs and 1,172 distinct original JPEGs, alongside the organizer’s JSON, Parquet and input records. The verifier downloads the release, rebuilds the notebook, checks the archive, reads the pictures and reproduces the purchase, excavation, survival and regression results. Use Python 3.12 and Zstandard. From the publishing checkout run

```sh
uv run --no-project --python 3.12 --with Pillow==13.0.0 --with polars==2.2.0 --with numpy==2.5.5 python benchmarks/pictured-mining/check_release.py /tmp/sdcp-mining-check
```

[Original game evidence](https://github.com/lucronn/sdcp/releases/download/pictured-mining-controls/mining-games.tar.zst) · [Evidence checksum](evidence.json) · [Notebook and source hashes](identity.json)
