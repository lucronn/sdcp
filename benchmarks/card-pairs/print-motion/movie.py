"""Compare both fresh shuffles using the same game clocks as the original evidence."""

import argparse
from review_pictures import HERE, sources
from film import film

if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--render", action="store_true")
    args = cli.parse_args()
    film(
        args.render,
        movie=HERE / "fresh-shuffles.mp4",
        source_for=sources,
        trial_title="Remembered-card trial",
        highlighted_choice=("f", 12, "The matching trains"),
    )
