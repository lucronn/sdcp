# Which reply slots did the organizer reach?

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

The next full run uses the downloadable Simon notebook on the same six-core profile. Its first attempt uses both save layouts and the four stock ten-minute games. [Registered thresholds and notebook identity](https://github.com/lucronn/sdcp/issues/94#issuecomment-7952026918)
