# The smaller car search on two fresh courses

On course A the released player reached **351** visible points and the smaller car search reached **351**. On course B they reached **349** and **349**. I selected the smaller car search for the practice notebook.

| Course | Player | Pictured peak | Race endings | Replies / 299 | Missed | Late replies | Dropped / refused | Organizer Parquet |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A | Released | [351](A-parent-peak.jpg) | 0 | 299 | 0 | 0 | 0 / 0 | 0.0 |
| A | Trial | [351](A-candidate-peak.jpg) | 0 | 299 | 0 | 0 | 0 / 0 | 0.0 |
| B | Released | [349](B-parent-peak.jpg) | 0 | 299 | 0 | 0 | 0 / 0 | 0.0 |
| B | Trial | [349](B-candidate-peak.jpg) | 0 | 299 | 0 | 0 | 0 / 0 | 0.0 |

Each pair used the same practice seed and original organizer game. The trial went second on course A and first on course B. The participant received the real pictures and gateway tool catalog. The score reader checked the original JPEGs against the game receipts. The table reports the pictured peak and the official output separately. The results include the last pictured score, completed scores, input errors and every missing frame.

[All four results](results.json) · [All original pictures, controls and Parquet files](races.tar.xz) · [Release decision](selection.json) · [Recheck the evidence](verify.py) · [Original CPU comparison](../)

From this folder, run `python verify.py ../../.. ../frozen.json races.tar.xz results.json` with Pillow, numpy and polars installed. Original archive SHA-256: `a8f160869eb83529bc49e4f0a08e3cb698be0f24b0506376c737bc61a13ac7ca`.

[Watch both live pairs and replay their requests through the downloaded notebook](../complete-replay/)
