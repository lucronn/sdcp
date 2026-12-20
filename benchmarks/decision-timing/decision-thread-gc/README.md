# Timing Python garbage collection during a contest move

In an earlier Linux maze game, the player took **173.0 ms** to choose a right arrow. The next scheduled picture never reached the notebook. The earlier clock measured the entire decision. It could not say whether Python stopped to collect objects during that time. [Earlier Linux run](../../pictured-toggle-puzzle/tile-diagrams/finish/linux-selected/) · [Question registered before play](https://github.com/lucronn/sdcp/issues/22#issuecomment-7894798916)

The new practice option records each collection that starts and ends on the thread choosing the move. Every decision gets an explicit record, even if the collector never ran. Start and end times come from the same monotonic clock as the normal decision timer. The collector also records CPU used by that thread. Saving the record happens after the decision timer stops. The tracer allocates objects of its own, so enabling it can change which turn triggers a collection. Other threads and time spent waiting outside the callback are outside this measurement.

## The same right arrow on each host

| New maze run | Whole callback | Garbage collection | Share | Next scheduled picture |
| --- | ---: | ---: | ---: | --- |
| Linux VPS, CPython 3.14.11 | 71.666 ms | 59.339 ms | 83% | Received |
| Mac, CPython 3.12.11 | 4.966 ms | 0.051 ms | 1% | Received |

Each host saw the same frame 512 and chose the same move as in its own original run. On Linux a generation-two collection reclaimed 38 objects. It used **44.058 ms of the decision thread’s 54.172 ms of CPU**. The reply reached the gateway in 76.695 ms, and frame 516 arrived. The result attributes the delay in this new run. The earlier 173 ms callback still has only its total time. [All decisions and clocks](results.json) · [Linux records](linux/) · [Mac records](mac/)

On Mac the expensive collection happened earlier. At frame 80, collections took **14.0 of 18.6 ms** inside the player. Both hosts used the same installed notebook. The Python versions, operating systems and hardware differ.

The four-game comparison delivered **596/596 scheduled replies per host**. Off Line scored 169, Blarglike scored 20, and the Cavebots battle display remained visible for at least 29.0 seconds. Asteroid Capitalist showed $540 on Mac and $550 on Linux. Those readings match each host's preceding run. [All eight results and the original clocks](results.json)

![Elapsed time in every maze callback on Mac and the Linux VPS, with time spent collecting Python objects highlighted](maze-collections.png)

The first Linux launch combined the Mac practice runner with older Linux helpers. The racing and maze observers failed to import their helpers and delivered zero turns. Cavebots and Asteroid Capitalist recorded 149 each. I retained that attempt and applied the tracing patch to the VPS’s own runner for the full comparison. [First launch and exact import errors](first-linux.json) · [Original first-launch output](first-linux.tar.gz)

The tracer is installed in the ordinary practice runner on both hosts. The Mac project passed 388 tests and the Linux project passed 323. The tests include a forced collection during a failed decision, a collection on a different thread, a second episode reusing a frame number and a missing record. [Mac test output](mac-suite.txt) · [Linux test output](linux-suite.txt) · [Installed-source verification](verify_source.py)

In a separate one-minute Linux Cavebots control, the organizer delivered **299/299 scheduled decisions** with zero refused, dropped or replaced controls. The binary decision clocks matched their JSON export byte for byte. All 299 clocks matched their collection records. The single recorded collection took 2.056 ms. [Control result](mapped-cavebots.json) · [Original clocks and organizer files](mapped-cavebots.tar.gz) · [Control registered before play](https://github.com/lucronn/sdcp/issues/22#issuecomment-7894886986)

## Reproduce it

For a new run, use the ordinary organizer notebook and dataset. The first command starts practice, and the second reads the measurement for a single move. The report checks every record in the run even when the output is filtered.

```sh
python practice_notebook.py runs/verified-notebooks/current.ipynb RUN \
  --official OFFICIAL_DATASET --games all --minutes 0.5 \
  --practice-date 2026-07-23 --hash-frames --reuse-tool-catalog --profile-gc
python practice_gc_report.py RUN --game blarglike --frame 512
```

Add `--profile-decisions-mapped` to use the binary clock writer. The collection report accepts either clock format. [Tracer](source/practice_gc.py) · [Report command](source/practice_gc_report.py)

To verify the published comparison, install NumPy, Pillow and Polars. From this directory run the commands below. The source check rebuilds both local practice runners from their previous versions. The game check reads the organizer's results, retained pictures and decision clocks on both hosts.

```sh
python -m unittest discover -s source -p 'test_practice_gc*.py'
python verify_source.py
python check.py
python check_first.py
python check_mapped.py
```
