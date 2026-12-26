# Replay the practice comparison

Use Python 3.12 with the organizer dependencies, Chromium, zstd and a C compiler with libjpeg. The workflow pins the Ubuntu environment. Both competition notebooks are attached to their respective releases. The study’s direct parent is the previous maze trial. [Previous notebook](https://github.com/lucronn/sdcp/releases/tag/maze-last-charge-crossing) · [Revised notebook and cameras](https://github.com/lucronn/sdcp/releases/tag/maze-visible-charge) · [Ubuntu workflow](../../../.github/workflows/maze-visible-charge.yml)

From this repository set the following shell variables. Set `WORK` to a new directory for the experiment.

```sh
STUDY="$PWD/benchmarks/maze-reserves/visible-charge"
QUAL="$PWD/benchmarks/maze-flower-approach/shared-arrow/pictured-landings/qualification"
RESTORE="$QUAL/../missed-approach/restore.py"
mkdir -p "$WORK/assets"
python "$QUAL/native.py" stage "$WORK" stock parent --study "$STUDY/study.json"
python "$QUAL/native.py" stage "$WORK" stock trial --study "$STUDY/study.json"
gh release download maze-visible-charge -R lucronn/sdcp -p 'ubuntu-*' -D "$WORK/assets"
python "$RESTORE" "$WORK/assets" "$WORK/records" --study "$STUDY"
python "$STUDY/outcomes.py" "$WORK/records" "$WORK/packages/trial" \
  "$WORK/packages/trial/kit" "$WORK/reproduced.json"
```

The outcomes reader checks the issued arrow, the immediately following acknowledgments and the later JPEG on which the robot occupies the original supply square. The paired score reader requires matching seeds and opening pictures, a complete clock on each arm and clean replies throughout. To run a fresh game pair, use the workflow’s `native.py run` command with a new work directory, the case name and the appropriate study manifest. Preserve each first result.

To reproduce the two independent historical decisions, restore the original November 12, 2035 camera from the preceding release’s supplemental study and pass its `extended12/trial` directory, staged revised package, kit and output path to `original.py`. Each counterfactual starts from its own matching prefix of recorded actions. [Original November camera hashes](../last-charge-crossing/extended/archives.json)

The later November 13 validation uses its own archive index. With the same downloaded assets, run the restore helper with a separate output directory and then select `nov13` on the score reader.

```sh
python "$RESTORE" "$WORK/assets" "$WORK/prior-records" --study "$STUDY/prior"
python "$STUDY/outcomes.py" "$WORK/prior-records" "$WORK/packages/trial" "$WORK/packages/trial/kit" \
  "$WORK/prior-result.json" --study "$STUDY/prior-board.json" --case nov13
```

The release also contains the two Mac camera streams and `mac-checks-records.tar.gz`. Extract that archive, place each stream inside its matching `mac100` or `mac200` directory as `decisions.zst`, and check the files against [the Mac archive index](mac-archives.json). The full candidate played the 100-second game. The 200-second game used the [one-line isolation patch](last-point-only.patch) and the [isolated package digests](last-point-only.json). Each package needs its original notebook, the corresponding source installed under `installed/`, its six compiled helpers and its `package.json`. Run `mac_checks.py CAMERA PACKAGE KIT NEW_AUDIT_DIRECTORY OUTPUT_JSON` once per game. [Original organizer workflow](../../../.github/workflows/maze-visible-charge.yml)

For the matched 200-second Mac pair, extract `mac200-previous-records.tar.gz` and `mac-checks-records.tar.gz`. Add `mac200-previous-decisions.zst` and `mac200-decisions.zst` as `decisions.zst` inside the corresponding folders. Point `PAIR/parent` at `mac200-previous` and `PAIR/trial` at `mac200`. Run `python "$STUDY/short_pair.py" PAIR OUTPUT_JSON`. It verifies the receipt chain, both landings, the peak scores, and the number of byte-identical pictures through the first different key. [Additional control archive digests](short-archives.json)
