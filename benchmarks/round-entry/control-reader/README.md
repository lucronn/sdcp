# Can a small model read the controls?

I changed the wording of one instruction. The same player went from scoring on ten games to scoring on five. In all five it spent a minute patiently pressing nothing. [Twelve games](../restart-phrases/transfer/summary.json)

I tested one question. Does this line tell the player to use Space both to start and to play again, without asking it to do something else?

[Train the model in Colab](https://colab.research.google.com/github/lucronn/sdcp/blob/main/benchmarks/round-entry/control-reader/train.ipynb) · [Notebook](train.ipynb) · [Fitted adapter](reader.safetensors) · [Training run](training.json) · [Decisions and timings](results.json)

## What it got right

I froze the model, the cutoff and the comparison. Three AI agents then each wrote eight valid instructions and eight near misses. The near misses include wrong buttons, restrictions, extra actions and lines that explain only half the job. All 48 were distinct and none matched a training or development line after normalization. [Frozen test](freeze.json) · [Test cases](cases.json) · [Evaluator](evaluate.py)

| Reader | Valid instructions recognized out of 24 | Wrong instructions accepted out of 24 |
|---|---:|---:|
| Revision 33 rule | 2 | 1 |
| Fine-tuned model | 15 | 1 |
| Accept if either says yes | 15 | 2 |

The model gave “Game over? Tap Space to play another round.” a score of **0.998**. That tells me how to retry. How do I start? The rule made a different mistake. It accepted an extra command to hold Space to open a map.

I wanted the two readers together to recognize at least 21, gain three or more over the rule and make zero mistaken accepts. They gained 13, missed nine and made two mistakes. **The model stays experimental.** The test measures instruction reading. The game scores above come from [revision 33](../restart-phrases/README.md).

On the twelve instructions that prompted this experiment, the rule recognized six, the model ten and the pair eleven. I’d already seen those instructions, so I kept them out of the 48 fresh cases. [Earlier instructions](../restart-phrases/transfer/registration.json)

## Training and speed

I used [Google’s two-layer BERT](https://huggingface.co/google/bert_uncased_L-2_H-128_A-2/tree/30b0a37ccaaa32f332884b96992754e246e48c5f). I froze 4,369,408 parameters and trained 4,353 in two rank-eight attention updates and a classifier. The 17,820-byte adapter needs the original model. The classifier reads one instruction line. The rule gets that line inside the usual game controls and objective. Both use a fixed one-button setting. [Training code and data generator](train.py) · [CPU reader](reader.py)

The training loop took 3.98 seconds on a Colab Tesla T4. It made eight passes over 3,840 generated examples. The generator uses generic controls and supplies another 256 examples for development. The model got all 256 right. The independent test above exposed the gap.

The offline reader on the Mac’s Apple M4 CPU agreed with Colab on all 256 decisions at the 0.90 cutoff. The largest probability difference was below 0.000001. Its first call after loading took 3.94 ms. Across 240 more calls the median was 0.69 ms and the 95th percentile was **0.83 ms**, including tokenization. The budget for this step was 25 ms.

## Checking the reader against revision 68

On December 31 I ran the frozen classifier on the 48 published instructions from the revision 72 study. Its single question is whether a tap of Space authorizes both the start and a retry. I replayed the selected revision 68 notebook on the same instructions in six control layouts and reproduced its original decisions. Each instruction went to the model once at the original 0.90 cutoff. [Instruction set and game recordings](../gesture-roles/README.md) · [Revision 68 decisions](../gesture-roles/held-parent.json)

| What the instruction permits | Instructions | Model accepts as start and retry | Revision 68 correct in all six layouts |
| --- | ---: | ---: | ---: |
| Start and retry | 24 | 12 | 3 |
| Start only | 6 | 0 | 3 |
| Neither | 18 | 1 | 18 |

Ten of the twelve valid instructions the model recognized got six skips each from revision 68. The model also accepted “Tap Space three times to get the engine running and start the race” with probability 0.962. Revision 68 skipped it in every layout. No normalized prompt matched a training or development line. This retrospective measures instruction reading. [All 48 model decisions](later-panel.json) · [Evaluator](later_panel.py)

To repeat the comparison, use the base-model directory from the next section. Run from this directory with the offline reader’s dependencies.

```bash
set -o pipefail
env VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 \
    python3 -B later_panel.py "$BASE" .. | cmp - later-panel.json
```

## Check the saved run

Follow [the revision 33 build](../restart-phrases/README.md#rebuild-revision-33) first. Keep the absolute paths in `OUT` and `STUDY33`. Run these commands here with Python, the player dependencies, NumPy, SciPy, tokenizers and safetensors.

Download the three base files once. The script checks each file against its recorded SHA-256.

```sh
set -e
BASE="$OUT/reader-base"
python -B - "$BASE" <<'PY'
from pathlib import Path
import sys
import train

train.base_files(Path(sys.argv[1]), download=True)
PY
```

The check runs offline. It compares the frozen inputs, all decisions, export agreement and the time limit. It prints fresh timings.

```sh
env VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -B evaluate.py check "$BASE" . "$STUDY33/modules" ../restart-phrases/transfer/registration.json
```

## Train again

The notebook runs the same training script and checks the exported weights on CPU. For a local run, add PyTorch and Transformers. The original versions are in the training report. Use an empty output folder. Training time and fitted values can vary across machines. The published examples are now available for regression checks. A fresh test needs new writers and unseen examples after the next freeze.

```sh
TRIAL="$OUT/new-reader"
SDCP_TRAIN_DIR="$TRIAL" python -B train.py
python -B evaluate.py freeze "$TRIAL/base" "$TRIAL" "$STUDY33/modules" ../restart-phrases/transfer/registration.json
cp cases.json "$TRIAL/cases.json"
python -B evaluate.py record "$TRIAL/base" "$TRIAL" "$STUDY33/modules" ../restart-phrases/transfer/registration.json
```
