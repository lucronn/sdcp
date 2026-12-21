# Six milestones from the original Linux desktop

These six tests ran in order on Linux with QEMU/KVM and virtio 2D. Each exited successfully. Each result file identifies the exact results of every earlier phase. The scorecards reproduce selected fields from those archived files. [Original receipt hashes](../../flood-input-recovery/gates.json)

| Phase | What the test measured | Evidence |
| --- | --- | --- |
| 1 | Restored the disk and running memory. The compositor continued producing frames. | [Milestone](https://lucronn.github.io/sdcp/#milestone-phase-1-restoring-a-running-linux-desktop) · [Scorecard](phase-1.json) |
| 2 | Tracked visible regions in 224 geometry packets, including a recreated surface. | [Milestone](https://lucronn.github.io/sdcp/#milestone-phase-2-following-visible-windows) · [Scorecard](phase-2.json) |
| 3 | Delivered pointer and keyboard input. Retrying the actions produced no duplicate input. | [Milestone](https://lucronn.github.io/sdcp/#milestone-phase-3-delivering-real-pointer-and-keyboard-input) · [Scorecard](phase-3.json) |
| 4 | Matched the replay of three planted faults. Removing the response frame suppressed the unsupported dead-click finding. | [Milestone](https://lucronn.github.io/sdcp/#milestone-phase-4-checking-whether-a-click-worked) · [Scorecard](phase-4.json) |
| 5 | Wrote zero crop payload bytes in ten seconds without a request. Five later acquisitions had five releases. | [Milestone](https://lucronn.github.io/sdcp/#milestone-phase-5-requesting-only-the-pixels-needed) · [Scorecard](phase-5.json) |
| 6 | Made 68 agent-tool calls and requested one crop. The findings matched on replay and the report survived reset. | [Milestone](https://lucronn.github.io/sdcp/#milestone-phase-6-replaying-an-agent-session) · [Scorecard](phase-6.json) |

To compare the public fields with the archived originals, run `python export.py /path/to/evidence --check`. The exporter verifies the six file hashes and all predecessor references before comparing the fields. This checks the retained evidence from the original run. [Exporter](export.py)
