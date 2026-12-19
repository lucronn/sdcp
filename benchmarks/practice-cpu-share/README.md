# Giving the contest runner more CPU time

On the same four-CPU VM, the four games finished in **8 min 13 s** with the larger share and **9 min 56 s** with the default. The player delivered **592 of 596 moves** with the larger share and **593** with the default. It recovered two maze turns and missed three more elsewhere. I kept the default after this comparison. [Recalculate all six runs](results.json)

| Game | Default CPU share | Larger CPU share |
| --- | ---: | ---: |
| Off Line | 148 | 148 |
| Blarglike | 147 | 149 |
| Cavebots | 149 | 147 |
| Asteroid Capitalist | 149 | 148 |

I repeated the maze four times with the identical player. The larger share cut the 95th percentile of the time between encoding a reply and starting to decode it by **41%** in the first pair and **43%** in the second. In the first pair, both runs delivered 147 moves. In the pair played in reverse order, the larger share delivered three fewer. All 585 replies decoded to their recorded controls. [Original paired comparisons](results.json)

| Run order | CPU weight | Moves out of 149 | Pictured points | Reply interval at the 95th percentile |
| --- | ---: | ---: | ---: | ---: |
| 1 | 100 | 147 | 20 | 6.20 ms |
| 2 | 300 | 147 | 20 | 3.63 ms |
| 3 | 300 | 144 | 16 | 3.27 ms |
| 4 | 100 | 147 | 20 | 5.77 ms |

Six of the eleven missing maze turns followed calls that spent **140–174 ms** between the old diagnostic's handler timestamp and the Python handler actually returning. That interval includes writing the diagnostic record and time the thread may have spent waiting to run. On the longest of those six, encoding the 72-byte right-arrow reply took 0.011 ms. These clocks were added for the four standalone mazes. The earlier 891 ms delay has only the older, broader timings. [Response measurements](results.json) · [Earlier Linux delay](../maze-july-board-filter/reply.json)

## How the comparison ran

The live desktop and the contest runner shared one four-CPU Debian guest. Each practice run got its own temporary systemd service under `user-1000.slice`. The baseline weight was 100. The trial weight was 300. Both could use all four CPUs, with the same quota and one renderer thread. Each service recorded its effective settings and the guest's CPU counters before and after play. The desktop stayed open throughout. [Order and thresholds recorded before the results](protocol.md) · [Service measurements](job.py)

Each circuit used the July 23 notebook, normal gateway deadlines and 30 game seconds in each of the four games. The four standalone mazes used the same notebook and seed. Extra timing hooks bracketed the original protobuf encoder in the notebook and decoder in the gateway. Each hook kept the original bytes and returned object. A fixed-size memory mapping held the extra timings until the game finished. The original diagnostic's handler log is timed separately. [Original gateway and notebook clocks](../decision-timing/rpc-boundaries) · [Response hooks](wire.py)

The reported reply interval starts when the notebook's serializer returns and ends when the gateway's deserializer starts. It includes the measured work of recording the outgoing bytes. It also includes the native gRPC path and any time either process waited to run. Percentiles use the nearest rank across all delivered turns in that game. Both treatments used the same hooks.

## Recheck

Run `python benchmarks/practice-cpu-share/check.py` with Pillow and Polars. It checks the six service lifetimes, every recorded turn, the four-game score pictures and output rows, the two copies of each serialized maze reply and the timing identities. It also checks that duplicate records, mismatched bytes, reversed clocks and the wrong service weight fail. [Checker](check.py)

For a fresh capture on a matching four-CPU guest, use the original practice project and organizer kit, the notebook identified in the protocol, a fresh output directory, and a transient service with the chosen CPU weight. Run the service as the desktop user in `user-1000.slice` and set `LP_NUM_THREADS=1` and `POLARS_MAX_THREADS=1`. Inside the service invoke the environment's Python with `job.py JOB.json WEIGHT NOTEBOOK SCRIPT ARGS...`. The ordinary circuit uses `practice_notebook.py NOTEBOOK RUN --official KIT --games all --minutes .5 --practice-date 2026-07-23 --hash-frames --profile-decisions --reuse-tool-catalog`. For a standalone diagnostic use `trace.py PROJECT KIT NOTEBOOK RUN`. The packers take the completed run. [Four-game packer](pack_four.py) · [Maze packer and official action decode](pack_maze.py)
