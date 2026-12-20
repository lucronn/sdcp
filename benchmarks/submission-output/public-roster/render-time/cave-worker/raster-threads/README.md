# Four or two software rendering threads in Cavebots

| Run order | Render threads observed | Wall time for 30 game seconds | Replies applied |
| --- | ---: | ---: | ---: |
| [default-1](default-1.tar.xz) | 4 | 57.1 s | 146 / 149 |
| [two-1](two-1.tar.xz) | 2 | 74.2 s | 148 / 149 |
| [two-2](two-2.tar.xz) | 2 | 74.2 s | 148 / 149 |
| [default-2](default-2.tar.xz) | 4 | 69.3 s | 147 / 149 |

Both two-thread runs missed the registered 15% speedup. All four games finished with zero browser restarts, callback errors, refused actions or dropped inputs. The organizer supplied no raw score. The default stays in use for the stock rehearsal. [Verified results](results.json)

The GPU process showed four llvmpipe worker threads in the default runs and two in the configured runs. Its Linux environment sample contained no visible value for the setting in any run. The launcher arguments and the named threads are recorded separately. [Launcher change](rehearse.py.patch) · [External thread sampler](raster_tasks.py)

Each run uses the same selected notebook, seed, 62 public assets and organizer gateway. The offline Linux worker has four virtual CPUs, 1.5 GiB of RAM and buffered access to its read-only software disk. The live desktop runs separately on the same VPS. The participant sees the usual competition SDK, and both ordinary save layouts run before each game. [Notebook identity](../../../../../falling-blocks/placement/rotation/identity.json) · [Machine and six gate receipts](machine.json)

The four trials request 30 game seconds in default, two-thread, two-thread, default order. The gateway alone receives the optional Mesa setting. Once a second, a process outside the gateway reads the GPU process's environment and Linux thread names. A name such as `llvmpipe-1` identifies a worker slot. Several pools can have a thread with the same name. [Registered comparison](https://github.com/lucronn/sdcp/issues/49#issuecomment-7880335409) · [Observer](raster_tasks.py)

The timing comes from the organizer's `episode_wall_s`. The original Parquet and JSON files, participant and gateway logs, two save receipts and external samples are inside each trial archive. With Python 3.12+, Polars and the system `patch` command, run `python3 test_options.py` and `python3 check.py` in this directory. [Trial order](schedule.tsv) · [Verifier](check.py)
