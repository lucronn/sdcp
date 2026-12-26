# Decide which size to decode before reading the board

The first November 12 pilot matched all 999 actions, HUD readings, raw boards and terrain corrections. Its full decisions used 3,266 ms of Mac CPU versus 3,168 ms for the selected player. On the 149 nonrepeating pictures that went through the full path, the trial used 1,027 ms versus 624 ms. It had already decoded the half-sized picture before checking the HUD.

Freeze a second variant on November 12. Read the original first 40 RGB rows before choosing a resolution. Every returned scene must still validate the entire JPEG. A changing floor or an unreadable HUD uses the selected full reader. Treat a lagging score exactly as printed. Hand the normalized RGB bytes to the existing tile reader without routing them through a temporary Pillow image. Preserve the original high-resolution terrain patches. The original parity, p95, CPU and live-game gates apply. Retain both trial results. [Registered comparison](registration.md)
