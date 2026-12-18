# Two missed maze decisions

The four-game Linux practice trace recorded 149 decisions in the racing, Cavebots and asteroid games, and 147 of the expected 149 in the maze. Both delayed movement requests were accepted by the game.

| Decision frame | Next missing decision | Request preparation | RPC | Agent inside RPC | Whole exchange |
|---:|---:|---:|---:|---:|---:|
| 4 | 8 | 18.980 ms | 204.488 ms | 71.317 ms | 223.518 ms |
| 472 | 476 | 35.771 ms | 124.896 ms | 22.107 ms | 160.708 ms |

The gateway and notebook each recorded garbage collections lasting at least 1 ms. None of those intervals overlapped either missed decision. The remaining RPC time includes transport, scheduling, decoding and other unmeasured work. This trace cannot assign it to one of those causes. [Original stage measurements](gc-circuit-relay.json.gz) · [Overlap comparison](gc-overlaps.json) · [Accepted action receipts](gc-phase-gaps.json)
