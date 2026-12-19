# One maze reply spent 173 ms writing its timing log

The notebook picked the right arrow. Before it could reply, its diagnostic logger spent **173 ms writing 294 bytes**. The game missed the next move. Formatting the line took 0.016 ms. The whole logging call used 0.065 ms of thread CPU, and no notebook garbage collection overlapped it. This was the same game picture and control as the previously recorded 891 ms reply. [Game picture](../maze-july-board-filter/linux-turn-212.jpg) · [Earlier timings](../maze-july-board-filter/reply.json) · [Measured intervals for every missed turn](results.json)

I tested saving the clocks in fixed-size records and formatting them after the game. Both pairs cut the slow-end CPU cost of recording a turn. The first pair delivered the same number of moves, and the second lost five with the fixed writer. I kept the immediate text writer as the reference method for this diagnostic. [Thresholds published before play](protocol.md)

| Run in order | Write method | Delivered / 149 | Pictured points | Writer CPU at p95 |
| --- | --- | ---: | ---: | ---: |
| 1 | Immediate JSON | 144 | 20 | 96.8 µs |
| 2 | Fixed record | 144 | 20 | 40.2 µs |
| 3 | Fixed record | 144 | 16 | 53.1 µs |
| 4 | Immediate JSON | 149 | 20 | 84.8 µs |

The second pair ran in reverse order. At p95, 95% of writes took the listed amount of thread CPU or less. Falling from 96.8 to 40.2 µs saved 58% in the first pair. Falling from 84.8 to 53.1 µs saved 37% in the second. All four runs used the same notebook, game seed, CPU weight and deadlines. [Original games and response checks](check.py)

In a fifth maze I timed the ordinary practice logger, which writes a different file. It delivered **149 of 149 moves** and scored **20**. Its slowest write took **44.4 ms** for 224 bytes, and the next move arrived on schedule. Across the four diagnostic runs, none of the measured final logging intervals overlapped a garbage collection. [Ordinary run, receipts and clocks](standard.tar.gz) · [Recalculation](standard_check.py)

## What the clocks cover

The notebook handler timestamps the choice it returns to the gateway. In the text run it immediately formats those timestamps and writes one line of JSON. In the fixed-record run it puts the same six pairs of clocks, frame number and game time into a preallocated file mapping. Once the game has stopped, the reader can rebuild the usual JSON lines. Each completed record carries a frame marker. A missing or duplicate frame, corrupt record, or conflicting output fails verification. [Recorder](journal.py) · [Round-trip and rejection checks](test_records.py)

Both treatments record wall time and calling-thread CPU before and after formatting and storing each row. They also record Python garbage collection in the notebook process. The write clocks include time inside the language-level operation. That elapsed time includes intervals when the thread was waiting to run, and the clocks cannot identify the underlying wait. The game outcome check uses the public game seed, picture, controls, action receipts, response bytes, score HUD and submitted output row. [Registered order and thresholds](protocol.md) · [Checker](check.py)

I also ran a separate maze through the ordinary practice profiler. A wrapper measured one call on its existing line-buffered file and matched the exact bytes to the original timing event. This run used the ordinary gateway and participant profiler. It does not contribute to either paired comparison. [Ordinary profile hook](standard.py) · [Reference check](standard_check.py)

## Reproduce

Run `python benchmarks/notebook-trace-write/test_records.py` and `python benchmarks/notebook-trace-write/check.py` with Pillow and Polars. The first command checks the original 585 notebook records, including retrying the JSON conversion. The second verifies the live comparisons from the published archives. [Results](results.json)

To capture a new 30-second run, invoke `trace.py text PROJECT KIT NOTEBOOK RUN` or `trace.py fixed PROJECT KIT NOTEBOOK RUN` using the practice environment's Python. Each run requires a new output directory. Use `pack.py RUN KIT ARCHIVE_DIRECTORY` to preserve the original run and validate every reply with the organizer's decoder. For the ordinary reference, use `standard.py PROJECT KIT NOTEBOOK RUN` followed by `standard_check.py RUN ARCHIVE.tar.gz`. The Linux trials used the previously verified weight-100 job configuration on the four-CPU guest. [Service configuration](../practice-cpu-share/job.py)
