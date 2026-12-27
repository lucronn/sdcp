# Interrupted camera on Mac

The earlier notebook finished the full 60 seconds of the five-ring game. While recording the following trial, the organizer reported a full filesystem while writing `gga_run_details.json`. Moving the incomplete run into the evidence directory then failed with the same error. The temporary directory was cleaned up. The [surviving log](mac-interrupted.log.txt) ends while handling the failure. I replaced local path prefixes with placeholders. There is no partial camera available to compare.

I kept the eleven complete recordings and [registered a replacement for the interrupted trial](https://github.com/lucronn/sdcp/issues/312#issuecomment-8116603261) before playing again. The new run uses the same Mac, five-ring game, seed, instructions, picture size, clock, reader and notebook. I cleared 1,891,786,401 bytes of Python bytecode from earlier practice directories where the corresponding source was available.

The [recorder](../requested-count/record.py) now writes each game into its own directory under the evidence folder. It removes that copy only after reading each file back from the completed archive and comparing it with the original. A failed write leaves the working files in place.
