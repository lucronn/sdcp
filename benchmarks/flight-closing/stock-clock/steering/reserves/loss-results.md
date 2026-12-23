# Waiting after a photographed reserve loss

| Player | Course | Cash earned | Best game | Ships left | Restarts | Decisions |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| released | stock | $2,190 | $2,190 | 5 | 0 | 599 |
| loss | stock | $2,190 | $2,190 | 5 | 0 | 599 |
| released | fresh | $2,110 | $1,670 | 6 | 1 | 599 |
| loss | fresh | $2,110 | $1,670 | 6 | 1 | 599 |

[Original registration](loss-registration.md) · [Exact criteria and original control choices](loss-result.json) · [Public archive hashes](loss-downloads.json)

To recreate the scorecard, extract `stock-released` from `flight-steering-cameras.tar.zst` and then extract `reserve-loss-cameras.tar.zst` into the same directory. Put the unpacked stock practice source at `released/source` beneath that directory and run `python loss.py DIRECTORY --audit`. [Public recordings](https://github.com/lucronn/sdcp/releases/tag/flight-visible-position-trials) · [Practice source](https://github.com/lucronn/sdcp/releases/tag/stock-flight-balance-pictures)

## Waiting only after a pictured reserve loss

The reserve-loss trial earned **$4,300** against **$4,300** across the stock and unopened two-minute courses. The trial changed six controls on stock and 14 on the unopened course. All 1,198 decision pictures matched the released player byte for byte. Both players ended with five ships on stock and six on the unopened course. The trial missed the registered game criteria, so the released notebook stays selected. [Per-course cash, best single game, ships and restarts](https://github.com/lucronn/sdcp/blob/main/benchmarks/flight-closing/stock-clock/steering/reserves/loss-results.md) · [Three additional camera recordings](https://github.com/lucronn/sdcp/releases/tag/flight-visible-position-trials) [Watch the game cameras](reserve-loss-steering.mp4#t=0.1)
