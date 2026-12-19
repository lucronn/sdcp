# Where six Linux decisions went missing

The Debian VM delivered 590 of 596 scheduled turns in a repeat with the frozen 4,056-point notebook. Off Line and Blarglike each missed two decisions. Asteroid Capitalist missed two together. Cavebots delivered all 149. This run used one renderer thread and recorded scheduler counters on the gateway and notebook threads. [Normal game receipts and pictures](../scheduled-circuit) · [Recalculated intervals at each gap](linux-result.json)

| Game and last delivered frame | What the clocks recorded |
| --- | --- |
| Off Line 204 | The gateway waited 136 ms for the client call. The notebook handler took 3.9 ms. |
| Off Line 500 | Preparing the request took 164 ms, including 157 ms of gateway CPU time. |
| Blarglike 12 | The player spent 164 ms on a decision, including 153 ms of CPU time and 11 ms runnable and waiting for a processor. |
| Blarglike 524 | The decision took 145 ms. The player used 62 ms of thread CPU time and waited 83 ms for a processor. |
| Asteroid Capitalist 20 | Two decisions went missing after a 511 ms exchange. The handler took 14 ms. The client call took 510 ms, including 0.55 ms of caller CPU time. |

The Linux counters measure time while a thread was runnable and waiting for a core. A long client call can also include network or process waits. Those clocks do not identify the cause of the remaining time in the Asteroid call. The 95th percentile of the 7,080 boundary reads was 0.106 ms.

Run the following from the repository root with the benchmark Python environment.

```sh
study=benchmarks/maze-flower-rescue
python "$study/scheduler/check.py" benchmarks "$study/scheduled-circuit" "$study/scheduler/linux.json.gz"
```

The capture used the existing [RPC probe](../../decision-timing/rpc-boundaries/rpc_probe.py), the [frozen notebook identity](../identity.json) and this folder's run.py, serve_hook.py and sched_probe.py staged together. Run the capture on Linux with the practice project, organizer SDK directory, frozen notebook and a fresh output directory as the four arguments to run.py. The packer takes the completed practice directory and a destination gzip filename.
