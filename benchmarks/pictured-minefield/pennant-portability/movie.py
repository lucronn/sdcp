"""Compare Linux before and after the flag correction and show every fresh pair."""
import argparse
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/"pennant"))
from film import main

if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    args=parser.parse_args()
    paths={"f":(HERE.parent/"pennant/linux/f/trial",HERE/"linux/f/trial")}
    labels={"f":("Reading the Linux flag", "Before the correction","With the correction")}
    for letter in "jklm":
        paths[letter]=[HERE/"linux"/letter/role for role in ("release","trial")]
        labels[letter]=("Four more unseen Linux boards","Released player","Revised player")
    main(args.check, locations=paths, headings=labels, movie=HERE/"linux-flags.mp4")
