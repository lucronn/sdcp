# Moving two files in Thunar

On December 6, 2026, I asked the agent to drag two named files into two folders. The first drag changed the list. On every layout, the next file moved up 36 pixels before the second drag. The agent read the list again and used one model turn per layout.

| Recording | Files moved | Time from layout to verified result |
| --- | ---: | ---: |
| [First layout](layout-1.mp4) | 2 of 2 | 6.00 s |
| [Second layout](layout-2.mp4) | 2 of 2 | 6.10 s |
| [Third layout](layout-3.mp4) | 2 of 2 | 5.94 s |
| [Fourth layout](layout-4.mp4) | 2 of 2 | 6.10 s |
| [First layout with the original compositor](layout-1-original-compositor.mp4) | 0 of 2 | Stopped after the first release |

The original and updated compositors saw the same starting filenames and contents on the first layout. The checks compared every file before and after by location, inode and content hash. They also checked the moving drag preview and physical release. [Four original scores](results.json) · [Matched control](baseline-comparison.json) · [Before and after file inventories](file-inventories.json) · [Checks against deliberately incorrect results](oracle-checks.json)
