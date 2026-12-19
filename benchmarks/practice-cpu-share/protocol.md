# Planned Linux practice comparison

Use the July 23 notebook with SHA-256 `b97c4859c12bda3a5866e28c88f2c07d55bf1e3e12b53c5bdaa8394cdd60f29b`. Its last ordinary Linux circuit delivered 590 of 596 moves. The live desktop and the practice runner share four guest CPUs.

Run two ordinary four-game circuits in order, at CPU weights 100 and 300. Then run four 30-second mazes with reply clocks at weights 100, 300, 300 and 100. Start each in a fresh temporary service with the same UID, user slice, affinity, thread settings, quota and organizer deadlines. Leave the running desktop alone. Keep the first games, including any failures.

Adopt the larger weight for local practice only if the four-game count improves and both adjacent maze pairs deliver more moves and cut the 95th percentile of the interval from the server finishing serialization to the client starting deserialization by at least 20%. Compare the original player, official status and output rows in all runs. Ordinary qualification governs the hosted notebook separately.
