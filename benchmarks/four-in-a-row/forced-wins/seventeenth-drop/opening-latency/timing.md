# Where the missed turn went

The eighth completed game reproduced the missed turn on the canvas board with clocks running on both sides of the request. The opening click was accepted. It arrived while frame 8 was rendering, so the next observation showed frame 12.

| First request, eighth game | Elapsed |
| --- | ---: |
| Prepare the observation | 1.9 ms |
| Send it to the player and enter the callback | 2.2 ms |
| Run the player's callback | 157.6 ms |
| Return the answer | 1.0 ms |
| Whole request | 162.7 ms |

The participant thread used 97.8 ms of CPU inside that 157.6 ms callback. The remaining 59.7 ms elapsed without advancing that thread's CPU clock. These timings locate the delay inside the callback. They cannot assign all of it to a particular import, the operating system or board search. In the separate cold profile, setting up all of the other games took 20.0 ms on the canvas opening. [Original clock components and input confirmation](live.json) · [Cold profiles and unprofiled timings](cold.json)

The three previous canvas starts took 63.8, 82.7 and 162.7 ms. The three revised starts took 83.6, 31.4 and 45.1 ms. The revised notebook kept frame 8 in all three launches. On the dashed board it also kept all 149 turns and won on the same pictured sequence. The eight completed runs include one restarted baseline after the local runner stopped. [Interrupted baseline](interrupted.json)
