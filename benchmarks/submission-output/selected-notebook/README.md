# Which notebook does practice actually run?

The public contest download and the local source build agreed. The normal local practice link pointed to an older notebook, `857bc765…`, from the first-person maze release. The selected download is `122ba54a…`, from the Hextris camera release. [Selected release](https://github.com/lucronn/sdcp/releases/tag/exact-puzzle-thumbnail)

From this publishing checkout, sync the contest workspace before starting practice. The command reads the project's public selection, verifies the release asset and installs the notebook under its SHA-256. The local practice entry is `runs/verified-notebooks/current.ipynb` in the contest workspace. Older versions stay in `by-sha256`. Use `--check` for a read-only comparison.

```sh
python3 benchmarks/submission-output/sync_notebook.py ../generalist-gaming-agent
python3 benchmarks/submission-output/sync_notebook.py ../generalist-gaming-agent --check
```

For the December 23 rehearsal, rebuild the selected release from its published source, run both Kaggle save layouts on Ubuntu and use the practice entry for four 30-second games with one participant. On the Mac use the owner's original competition ZIP. Preserve both the raw organizer score and the saved numeric value for every game. [Frozen release and source](release.json) · [Organizer's submission procedure](https://www.kaggle.com/competitions/generalist-gaming-agent/data)
