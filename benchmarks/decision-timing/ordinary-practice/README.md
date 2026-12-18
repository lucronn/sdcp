# A race turn went missing on the way back

The VPS agent chose to wait on race frame 92. It finished in **2.8 ms**. Two independent process clocks recorded **165.3 ms from the notebook handler returning to the gateway client getting the reply**. The game counted the reply at frame 96. The next picture the agent saw was frame 100. In two earlier runs, the identical picture and move took 5.4 and 6.0 ms end to end, and frame 96 arrived both times. The 165 ms interval includes the independent logger writing its record, gRPC returning the response and the client getting CPU time. These clocks do not separate those costs. [Raw race clocks and controls](games/linux-witness.json.gz)

On one Cavebots turn the VPS took **140.84 ms** to return “skip.” The request was ready **137.1 ms** before the agent started. Choosing the move took **0.033 ms**. On the identical picture an earlier run of the same notebook returned the same move in **3.661 ms**. The next scheduled picture was frame 260 and arrived in both runs. [Four clocks and the input receipts](results.json)

In Asteroid Capitalist, one callback stayed open for **746.8 ms**. Its calling thread used **4.1 ms** of CPU. The game missed frames 520, 524, 528 and 532. Other threads and time waiting are outside that CPU reading. [Original asteroid clocks](games/linux-witness.json.gz)

![Three replies with delays before, during and after the participant callback](reply.png)

The regular practice command now records this breakdown with `--profile-decisions`. It measures request preparation, the interval until the participant starts, the participant itself and the interval from its return until the gateway has the reply. The 137 ms interval includes handing the request to the transport, scheduling, receiving and decoding it. Those four clocks cannot assign the pause to a particular operation within that interval. The earlier 185 ms skip at frame 308 had only an enclosing timer and a callback timer. [Ordinary profiler](practice_timing.py) · [Earlier Cavebots run](../../cave-three-nine/selection)

## What the agent actually played

The original and revised Mac runners saw the same 149 of 149 common pictures and made the same 149 moves in a 30-second cave game. The new one-minute VPS run matched the earlier run of the same notebook on 299 pictures and 299 moves. Both VPS minutes used the same notebook, practice date and seed. [Organizer receipts, original turn logs and score files](games)

| Four-game VPS check | Turns received | Independently timed | Slowest whole reply |
| --- | ---: | ---: | ---: |
| Off Line | 148 / 149 | 148 | 170.0 ms |
| Blarglike | 149 / 149 | 149 | 83.6 ms |
| Cavebots | 149 / 149 | 149 | 26.0 ms |
| Asteroid Capitalist | 145 / 149 | 145 | 753.3 ms |

Across this circuit and the separate one-minute Cavebots game, the VPS delivered **890/895** scheduled turns. The verifier joins eleven independently measured intervals to each turn and checks the order of their boundaries against the ordinary timers. It also checks that the four ordinary intervals sum to the measured reply to the nanosecond. The second set of timers ran in the local test harness. [Raw and independent timestamps](games/linux-witness.json.gz) · [Predeclared checks](https://github.com/lucronn/sdcp/issues/22#issuecomment-7847646212)

## The installed runners

Both hosts launched the updated practice command from their existing projects. The Mac received 149/149 turns and the VPS received 149/149. The Mac's final runner was also checked against the independent clock on all 149 turns. An old parent runner completed 44/44 turns against the new child using the original callback-only profile. A fully unprofiled run completed 44/44 turns. The selected notebook and editable participant on each host kept their original identities. [Installation records](installations.json)

The build checks passed 346 Mac tests and 286 Linux tests. The initial test command omitted the organizer package from its Python path. Both suites were rerun with that dependency. The first compatibility launcher stopped before a game started because it had not registered its imported module. The corrected launcher produced the 44-turn legacy game above.

## Reproduce

Run the following commands from the repository root with Python 3.12+, Git, Pillow and Polars. The checker rebuilds both host-specific runners from their original bytes, rejoins the two clock journals, checks exact inputs and pictured frame hashes, reads the original Parquet output, and compares release identities.

```sh
study=benchmarks/decision-timing/ordinary-practice
PYTHONPATH=benchmarks/decision-timing/decision-grid python -m unittest discover -s "$study"
python "$study/verify.py" > /tmp/ordinary-clock-results.json
diff -u "$study/results.json" /tmp/ordinary-clock-results.json
```

Each raw game archive contains the organizer practice result, the actual listener and served participant identity, the per-game turns and the notebook's callback journal where applicable. Sample opening JPEGs are indexed by SHA-256 in the same archive. Unobserved turns before the first or after the last reply do not have two bounding observations. The checker reports them among the schedule's missing frames. Interior gaps include the next observed input receipt when one was available. [Runner source and notebook hashes](identity.json) · [Reproducer](verify.py)
