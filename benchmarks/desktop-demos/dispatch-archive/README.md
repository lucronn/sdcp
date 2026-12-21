# Original Linux desktop trials

The dispatch experiment guide cites 216 measurement files. Those files and the runs they identify contain 308 distinct recordings. The collection covers 121 document lookups, 110 dispatch-desk recordings, 70 scrolling trials, six file-manager recordings and one parcel-desk recording. Five already had public replay links.

The recording index links every film by task and UTC time. It includes 67 files the recorder marked partial. When a run has a score or exit code, the index shows it alongside the video. [Browse the recordings](RECORDINGS.md) · [Original filenames, hashes and measurement references](trials.json)

## Six document lookups

The agent had to read a route from one document, find it in a second, and report the word beside it. Three of six assignments finished. On the styled page it stopped after 14.94 seconds because it could not confirm the scroll. [Original six-run scorecard](six-lookups.json)

| Page | Outcome | Recorded time |
| --- | --- | --- |
| [Large print page](https://lucronn.github.io/sdcp/#replay-a7c9fa5fa3cd6fd8) | Finished | 31.78 s |
| [Dark page](https://lucronn.github.io/sdcp/#replay-32fdf6cf6e99e9f3) | Finished | 35.86 s |
| [Styled page](https://lucronn.github.io/sdcp/#replay-5ba429a2d6f5c918) | Stopped | 14.94 s |
| [Large print page](https://lucronn.github.io/sdcp/#replay-de302e02e4c149e4) | Stopped | 26.16 s |
| [Dark page](https://lucronn.github.io/sdcp/#replay-b2b95179eefabe11) | Stopped | 41.52 s |
| [Plain text page](https://lucronn.github.io/sdcp/#replay-c233d2b11e7aa71c) | Finished | 30.69 s |

The importer reads the cited fixture measurements, checks which runs they name, and identifies copies by the hash of the original MP4. The source hashes and captured outcomes are in the recording index. [Importer](../../../site/dispatch_trials.py)
