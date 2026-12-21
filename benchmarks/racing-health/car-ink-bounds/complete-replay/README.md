# Replay an original Off Line race through a contest notebook

This command starts the downloaded participant and sends the captured requests through the organizer's prediction endpoint. It restores the actual per-turn clock, remaining key-hold time, both camera strips, previous input receipt, held keys and tool catalog. Each game gets a fresh participant. The recorded answer is used to check the returned action after the call.

Use the Python dependencies in the [stock Linux environment](../../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt). Supply a contest notebook, its matching source release for the practice launcher, and a race archive made by the complete recorder. Choose a new output directory.

```sh
python replay_notebook.py sdcp-contest.ipynb practice-source.tar.gz races.tar.xz replies
```

The command verifies the SDK sources and public game registry against the original Kaggle kit. To work offline, append `--kit /path/to/generalist-gaming-agent.zip`. The output includes every requested and returned action, the first difference in each run, and the original request and image hashes. A different action can affect subsequent gameplay, so later replies are comparisons on the recorded course. The older race archives omitted some observation fields and cannot support this full-request check.
