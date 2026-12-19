# Recording a decision before writing its timing log

The new mode cut CPU time spent recording each move by **93% on Mac** and **91% on Linux**. It wrote the same JSON bytes in all 24 paired measurements. Formatting those records later costs CPU as well. When the export is included, Mac used 5.21 µs per move against 3.48 µs for text. Linux used 10.16 against 7.27 µs. The option is available on both practice machines. I kept text profiling as the reference. [All writer measurements and game results](results.json)

| Machine | Text CPU before reply | Mapped CPU before reply | Text game | Mapped game |
| --- | ---: | ---: | --- | --- |
| Mac | 3.33 µs | 0.22 µs | 149/149 moves, 20 points | 149/149 moves, 20 points |
| Linux | 7.17 µs | 0.61 µs | 148/149 moves, 20 points | 146/149 moves, 16 points |

All 149 Mac pictures and commands matched between runs. The median time from finishing the callback to receiving its reply was 0.305 ms with text and 0.311 ms with mapped recording. On Linux only 19 pictures and commands matched. Their median return time fell from 0.777 to 0.701 ms, while the slowest matched full reply increased from 97 to 198 ms. One pair of games per machine gives no reliable live speed gain. Both Linux runs reached floor four. The text run collected five food there and the mapped run collected four. [Mac game records](mac/episodes/) · [Linux game records](linux/episodes/)

Both full 350-test suites passed. The existing Linux practice checkout has a different observation module revision, so I applied just the recorder changes to its regular entry point and tested the installed flags and clock readers. On this 30-second game the optional raw clock file was 65,560 bytes before compression. [Mac tests](mac/suite.log) · [Linux tests](linux/suite.log) · [Installed Linux source checks](linux/installed-harness.json)
Local practice can record the time a player starts and finishes a move. The text profiler formats and writes a JSON line before the game gets the command. The new `--profile-decisions-mapped` option puts the clock values in a fixed-size record in shared file pages. After the episode, the gateway reads those records and writes the same JSON lines. [Implementation patch](practice.patch) · [File format and reader](practice_clock_file.py)

I registered two tests. The first replayed 596 actual callbacks through both writers, twelve times per machine. The target was at least a 30% drop in median recording CPU on both machines, with the new writer faster in at least nine of twelve pairs on each. This times the recorder separately from the subsequent export. The second test played the same 30-second organizer maze in both modes on both machines. The measured return time starts when the callback ends and stops when the gateway receives the command. [Registered protocol](protocol.json) · [Writer measurement](measure_writes.py) · [Organizer runner](run_pair.py)

Run `python check.py` with Pillow, NumPy and Polars to reproduce the results from the original clocks, game controls and score pictures. The check also decodes the saved binary records and compares their JSON output byte for byte with the participant log. [Verification code](check.py)
