# Checking the notebook Kaggle returned

Kaggle completed version 1 of the selected Simon release as a private CPU notebook with Internet disabled and the competition data attached. The source download was 979,577 bytes. The version returned by Kaggle was 844,152 bytes. Kaggle joined each cell's lines into a single string and compacted the JSON. Reconstructing that representation from the public download produced the exact returned SHA-256. All 26 cell sources matched. Kaggle saved the six expected Linux helpers and the organizer's 853-byte placeholder. [Version receipt](hosted.json) · [Identical Parquet bytes](../../../submission-output/kaggle-save/hosted-submission.parquet) · [Public notebook](https://github.com/lucronn/sdcp/releases/download/last-pictured-flash/sdcp-contest.ipynb)

I ran the returned notebook on Mac as one participant through four consecutive 30-second games under the organizer's gateway. Across the four games, all **596 controls** and **596 decision-time pictures** matched the original release qualification. Each game drew 600 frames and returned 149 replies. The following observations confirmed the same accepted input and timing for all 592 controls with a subsequent receipt. [Each game and its counters](comparison.json) · [Fresh camera, action and organizer records](returned-circuit.tar.gz)

| Game | Visible result from both notebooks |
| --- | ---: |
| Off Line | 168 points |
| Blarglike | 20 points |
| Cavebots | At least 29 seconds of battle |
| Asteroid Capitalist | 540 dollars earned across lives |

The hosted save ran on Kaggle. The four games ran on the Mac. The official competition score comes from a separate 32-game rerun. [Organizer's instructions](https://www.kaggle.com/competitions/generalist-gaming-agent/data)

## Reproduce the comparison

Use Python 3.12 and Polars. From this directory in the public repository, download the selected notebook and the original qualification circuit. The second archive contains the fresh game records from running the returned notebook. The checker verifies the two notebook digests and their cell contents before it compares the per-turn cameras, controls, acknowledgments and visible results. You can reproduce the returned file from the public notebook or supply a private version pull with `--returned-notebook`.

```sh
work=$(mktemp -d)
gh release download last-pictured-flash -R lucronn/sdcp \
  -p sdcp-contest.ipynb -p stock-and-saves.tar.xz --dir "$work"
tar -xf "$work/stock-and-saves.tar.xz" -C "$work"
tar -xf returned-circuit.tar.gz -C "$work"
python ../../../submission-output/kaggle-save/recheck_circuit.py \
  ../package.json hosted.json "$work/sdcp-contest.ipynb" \
  "$work/mac-stock/candidate" "$work/returned-circuit" comparison.json
```

For a new release, use the [versioned Kaggle checker](../../../submission-output/kaggle-save/) with `--retain-notebook` and pass its local `returned.ipynb` to the practice runner.
