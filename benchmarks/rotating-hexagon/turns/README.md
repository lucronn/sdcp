# Can steering beat letting the blocks land?

The start-only notebook earned nine pictured points on its first December board without turning once. The steering trial watches the six faces of the central hexagon. Along each face it measures the attached colors and the closest separated piece. It tries six possible landing positions, looking for a connected group of at least three. It sends one arrow and waits for the rotation to settle. [Participant code](player.patch) · [Start-only control](../builds.json)

Play the start-only and steering notebooks for 30 game seconds on both earlier seeds and two new seeds. Each must return all 149 decisions. Compare the final printed board score and report turns, duration and incomplete readings. On the new seeds require a higher total and at least the control score on each. A new contest release also needs broader compatibility checks. [Four registered seeds](courses.json) · [Steering notebook and its packaging parent](builds.json)
