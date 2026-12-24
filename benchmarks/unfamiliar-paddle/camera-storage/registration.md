# Restore every original camera byte

On 200 consecutive July release pictures, ordering the originals and using a longer Zstandard history produced 8.30 MB. Giving every JPEG block group a fixed restart boundary produced 1.53 MB. The blocks retain their original quantized values. Freeze the restart interval at one minimum coded unit and the compressor at Zstandard level 3 with a 128 MiB history.

Test the complete July release and trial archives, including all public controls and receipts. Compare with the two original GitHub release downloads and a chronological archive of the untouched JPEGs. Require a fourfold reduction against both original downloads, restore all files and check all JPEG digests. For a JPEG that cannot be reversed byte for byte, keep the original. Report any failures and encoding time. The game, notebook and display are independent of this offline archive.
