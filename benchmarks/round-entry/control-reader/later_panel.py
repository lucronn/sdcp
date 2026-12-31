"""Compare the frozen one-button classifier with revision 68's recorded decisions."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path

from reader import Reader
from train import THRESHOLD, digest, examples, normalized


MODEL_FREEZE = "db0fe295bff927559d74d2ddfdc194f9a57b0f93209091bdd0246816f5edbc54"
PLAYER_REPORT = "df82e4d9e771f43c6e253f5cddb7f7f6661e8f2e602e2a3f819815c721b7813a"


def pinned_json(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Unexpected contents of {path}")
    return json.loads(raw)


def compare(base, rounds):
    fitted = rounds / "control-reader"
    panel = rounds / "gesture-roles"
    freeze = pinned_json(fitted / "freeze.json", MODEL_FREEZE)
    for name in ("reader.py", "train.py"):
        if digest(Path(__file__).with_name(name)) != freeze["scripts"][name]:
            raise ValueError(f"Unexpected inference source {name}")
    pinned_json(fitted / "training.json", freeze["training"])
    reader = Reader(base, fitted)
    if reader.card["adapter"] != freeze["adapter"] or THRESHOLD != freeze["threshold"]:
        raise ValueError("The model or decision threshold differs from the original study")
    reader.check_export()

    player = pinned_json(panel / "held-parent.json", PLAYER_REPORT)
    mixed = pinned_json(panel / "deck.json", player["deck"])
    practice = pinned_json(panel / "heads.json", player["heads"])
    prompts = []
    for case in mixed:
        expected = "retry" if case["retry"] else "first" if case["launch"] else "skip"
        prompts.append(("mixed", case["id"], case["text"], expected))
    prompts.extend(("practice", number, line, "retry") for number, line in enumerate(practice, 1))
    training, development = examples()
    seen = {normalized(line) for line, _ in training + development}
    rows = []
    for (suite, number, line, expected), prior in zip(prompts, player["results"], strict=True):
        if (suite, number, expected) != (prior["suite"], prior["id"], prior["expected"]):
            raise ValueError(f"Prompt and player report disagree at {suite} {number}")
        probability = reader.predict(line)
        accepted = probability is not None and probability >= THRESHOLD
        rows.append(dict(suite=suite, id=number, text=line, expected=expected,
                         r68_matched=prior["matched"], model_accepts_start_and_retry=accepted,
                         probability=None if probability is None else round(probability, 4),
                         fit_overlap=normalized(line) in seen))

    counts = {}
    for label in ("retry", "first", "skip"):
        group = [row for row in rows if row["expected"] == label]
        accepted = [row for row in group if row["model_accepts_start_and_retry"]]
        counts[label] = dict(cases=len(group), model_accepts=len(accepted),
                             r68_matches=sum(row["r68_matched"] for row in group),
                             model_accepts_on_r68_misses=sum(not row["r68_matched"] for row in accepted))
    return dict(model_freeze=MODEL_FREEZE, adapter=freeze["adapter"], threshold=THRESHOLD,
                notebook=player["notebook"], player_report=PLAYER_REPORT, deck=player["deck"],
                heads=player["heads"], fit_overlaps=sum(row["fit_overlap"] for row in rows),
                counts=counts, decisions=rows)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("base", type=Path, help="Directory containing the pinned BERT files")
    cli.add_argument("round_entry", type=Path, help="Published benchmarks/round-entry directory")
    args = cli.parse_args()
    if not __debug__:
        cli.error("Run with assertions enabled for the original model export checks")
    print(json.dumps(compare(args.base, args.round_entry), indent=2, ensure_ascii=False, allow_nan=False))
