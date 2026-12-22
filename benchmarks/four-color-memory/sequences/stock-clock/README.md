# Which reply slots did the organizer reach?

## The released Simon notebook on the full clock

The `pictured-flash-sequences` notebook (`816b0b47`) passed **3 of 4** full-length games on the six-core Debian guest. The earlier racing release passed 2 of 4. The Simon notebook applied 11,993 of 11,996 scheduled replies. Both save layouts produced the expected placeholder. The organizer recorded 0 notebook callback errors.

| Game | Game seconds / 600 | Drawn / 12,000 | Applied / 2,999 | Slots after end | Reached without a reply |
| --- | ---: | ---: | ---: | ---: | ---: |
| Off Line | 600.0 | 12,000 | 2,999 | 0 | 0 |
| Blarglike | 600.0 | 12,000 | 2,999 | 0 | 0 |
| Cavebots | 600.0 | 12,000 | 2,999 | 0 | 0 |
| Asteroid Capitalist | 599.45 | 11,989 | 2,996 | 3 | 0 |

Asteroid Capitalist used all 794.3 real seconds available for play. The organizer stopped it at 599.45 game seconds, **11 frames short of ten minutes**. The last three scheduled replies fell after that point. Across all four games, the organizer applied every reply due before the clock stopped, including decisions to skip input. The previous six-core run stopped the space game 21.3 game seconds early. [Organizer readings and clocks](results.json)

| Game | Real seconds playing | Available real seconds after load and stop reserve | Notebook CPU cores | Chrome graphics CPU cores | CPU sample coverage |
| --- | ---: | ---: | ---: | ---: | ---: |
| Off Line | 600.3 | 794.7 | 0.0177 | 0.0422 | 99.37% |
| Blarglike | 709.2 | 794.4 | 0.0321 | 1.5922 | 99.34% |
| Cavebots | 655.9 | 793.4 | 0.0144 | 2.1808 | 99.93% |
| Asteroid Capitalist | 794.3 | 794.3 | 0.0122 | 1.4371 | 99.59% |

The full rehearsal has 189 host power readings. Every reading showed AC power. The organizer supplied no raw scores and wrote four 0.0 rows.

[Original guest archive](linux-originals.tar.gz) · [Recomputed results](results.json) · [Host power samples](power.jsonl) · [Release download](https://github.com/lucronn/sdcp/releases/tag/pictured-flash-sequences)

Run `uv run --no-project --with nbformat --with polars python verify.py /path/to/sdcp-contest.ipynb` to verify the downloaded entry and rebuild the report.

## Previous racing release

The previous six-core Debian run applied **11,888 of 11,996** scheduled replies. Its last game stopped at 578.7 seconds. Of the 108 missing replies across four games, **107 were scheduled after the space game had already stopped**. Cavebots reached one slot without applying a reply. [Original organizer and process records](../../../racing-health/car-ink-bounds/stock-linux/linux-originals.tar.gz)

| Game | Final game seconds | Replies applied | Slots after the end | Slots reached without a reply |
| --- | ---: | ---: | ---: | ---: |
| Off Line | 600 | 2,999 | 0 | 0 |
| Blarglike | 600 | 2,999 | 0 | 0 |
| Cavebots | 600 | 2,998 | 0 | 1 |
| Asteroid Capitalist | 578.7 | 2,892 | 107 | 0 |

The organizer advances the game at 20 virtual frames per second. It presents the first observation at frame 4. The earliest frame at which a reply can take effect is frame 8, then every four frames through frame 12,000. The last game reached frame 11,574, so its last possible reply was at frame 11,572. The organizer counted 2,893 gateway steps and 2,892 applied replies. This comparison uses the applied count. Legal skips count as applied replies. [Clock calculation](reply_windows.py) · [Previous run and graphics timings](../../../racing-health/car-ink-bounds/stock-linux/)

A missing picture is a separate measurement. The maze clock reached frame 12,000 and applied all 2,999 replies. Its camera drew only 11,999 pictures. A slot with no applied reply identifies a gap at or before the final virtual frame. The counters alone cannot assign that gap to a specific process.

## Reproduce the counts

Run these commands from this directory with Python 3.12 or later.

```sh
python3 verify.py --previous
python3 -m unittest discover -p 'test_*.py'
```
