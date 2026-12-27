# Does the saved notebook make the same move?

The [trial](README.md) includes the faster maze reader and a fix for a 32.4-second wait after clearing a row. The previous entry is [maze-common-step](../../maze-reserves/common-step/selection.json). I will compare the new [public download](candidate.json), the serialized upload and the copy Kaggle returns.

## Conditions for selection

1. Check the source, notebook and seven compiled helpers against the [package](package.json). Rebuild the public file from source and the private file from the 31 ordered cells. Verify all 29 installed Python files.
2. Replay **32,791 replies** on each copy. Match the 24,700 [other decisions](regression.json), including four mazes, then match the trial's [3,596 older block decisions](controls/original-trial.json) and [4,495 new ones](controls/live-trial.json). On the older E camera the first change must be Up at frame 2652. Use the actual paired runs for score comparisons.
3. Run the [Ubuntu rehearsal](../../../.github/workflows/rehearse-selected-practice-entry.yml) on the selected download and the trial. Verify all 102 organizer files, both competition input layouts and all four 30-second practice games. Compare the Mac private copy to the previous private player on the same host. Each comparison must match the seeds, 596 decision pictures and commands, four visible results and 592 following receipts, with zero input timeouts.
4. Verify the private CPU version with Internet off, competition data attached and the expected placeholder parquet output. Freeze the public and upload evidence before saving. Keep a failed attempt and withhold promotion if a check fails.
5. If the checks pass, verify the selected download and a fresh Ubuntu installation. Rehearse the versioned client request with transport stopped locally. This qualification uses zero ranked submissions.

[Watch the comparison](https://lucronn.github.io/sdcp/#replay-2e95ff8c8aa3aed0) · [Pictures and timing](results.json) · [Previous qualification](../../maze-reserves/common-step/qualification.md)
