# Qualifying the first sideways step

The new player cleared 29 rows across three fresh practice boards. The selected one cleared 21. I want to see whether the notebook Kaggle sends back plays exactly like the one I tested. [First games](README.md) · [Public candidate](candidate.json) · [Replay](https://lucronn.github.io/sdcp/#replay-32733473fec20768)

## Checks before I switch the download

- Recheck the [two Ubuntu runs](ubuntu-records.json) and the earlier Ubuntu control. Require the 102 organizer files, both supported data layouts, 31 cells, seven libraries and one placeholder row per save. The first control download returned HTTP 503 before play. I retained the retry on the same revision.
- Save one private CPU version using the competition files with Internet off. Compare the returned notebook cell by cell. Check its Parquet output and seven compiled libraries. Compare all 29 Python files including the five packed modules.
- Replay the returned player on [its four practice boards](controls.json). Require all 3,596 commands to match. Also require all [19,904 recorded decisions](regression.json) on the other games to match, both in the offline upload check and after the save.
- Run the returned copy on Mac for 30 seconds per starter game. Compare each host against the corresponding [selected notebook results](../../maze-reserves/harvest-step/entry.json). Require 596 matching pictures and decisions, all 592 following acknowledgments, matching scores and zero input timeouts on each host.
- Check the separate development build before staging, after applying the change and after installation. Check the published download and the saved version again. Rehearse the ranked request locally with the submission transport intercepted.
