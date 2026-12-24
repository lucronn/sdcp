# Checking a lane once per picture

The released Frogger player sampled the same traffic and visibility pixels every time it compared two pictures. The first revision sampled each pictured lane once and saved its visible and occupied columns in two bit masks. They share the original 240-picture history limit. The player intersects the visible columns when it asks whether a traffic pattern repeated. It uses the same thresholds and requires the same number of visible pixels as the original player. [Implementation](reader.patch) · [Boundary tests](test_traffic_history.py)

Across three recorded courses, outcome parity held for all 1,344 moves and all 1,260 traffic queries. The original found a repeat in 711 queries. Saving the lane samples cut whole-decision CPU by 7.4% on Mac and 7.5% on Ubuntu. Neither reached the registered 10% requirement. [Original requirements](registration.md) · [Mac timings](mac.json) · [Ubuntu timings](ubuntu.json) · [Ubuntu run](https://github.com/lucronn/sdcp/actions/runs/51541263236)

The second revision also changes how the player measures the time a frog takes to hop. [Hop pixels, timing and original games](hop-region/)
