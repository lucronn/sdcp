"""Check the release-label repair against all sixteen previously observed SDK minutes."""
from argparse import ArgumentParser, Namespace
from collections import Counter
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory


REGISTRATION = "61ba7d5048d144a1ac08044d112c41fc90292f5a22d1654c3bacf572ae626c8e"
FAMILIAR = "0daa5e73565a334668b4c255efa71844b4cc6f727260bf0747f60002d6d57a21"
ORIGINAL = "dcd4d1cca2b3fb83f9ba77fa10a084d273eb25cb85ae1e166635143cc4d2af92"
REPAIR = "pizzaarrow"


def candidate(args, judge, previous):
    from panel import digest, read

    book = args.r32 / "sdcp-contest.ipynb"
    player = judge.identity(book)
    build = read(args.r32 / "build.json")
    assert build["previous"] == previous["notebook"]
    assert build["patches"] == read(args.r31 / "build.json")["patches"] | {
        "release.patch": digest(Path(__file__).with_name("release.patch"))
    }
    assert player == dict(notebook=build["notebook"], modules=build["files"])
    files = player["modules"]
    assert files.keys() == previous["modules"].keys()
    assert [name for name in files if files[name] != previous["modules"][name]] == ["agent.py"]
    assert not read(args.r32 / "imports.json")["errors"]
    assert all(digest(args.r32 / "modules" / name) == pin for name, pin in files.items())
    return book, player


class Comparison:
    def __init__(self, args):
        self.args = args
        rounds = args.benchmarks / "round-entry"
        paired = rounds / "paired-controls"
        self.familiar = run_path(str(paired / "familiar.py"))
        self.prior = Namespace(benchmarks=args.benchmarks, kit=args.kit, source=args.source, cache=args.cache,
                               build=args.r30, candidate=args.r31, results=paired / "recordings")
        self.combined = self.familiar["movement"](self.prior)
        self.judge, self.known, self.panel, _, self.r31 = self.familiar["inputs"](self.prior, self.combined)
        from evidence import Recordings
        from panel import digest, read

        assert digest(paired / "familiar.json") == FAMILIAR
        self.receipt = read(paired / "familiar.json")
        assert self.receipt["panel"] == self.familiar["PANEL"]
        assert self.receipt["notebook"] == self.r31["notebook"]
        assert list(self.receipt["games"]) == self.known["names"]
        assert digest(args.transfer / "registration.json") == REGISTRATION
        self.plan = read(args.transfer / "registration.json")
        assert digest(args.transfer / "freeze.json") == self.plan["freeze"]
        frozen = read(args.transfer / "freeze.json")
        assert self.receipt["registrations"] == frozen["registrations"] == self.known["registrations"]
        assert self.receipt["build"] == digest(args.r31 / "build.json") == frozen["builds"]["r31"]
        assert self.panel["build"] == frozen["builds"]["r30"]
        assert self.r31 == frozen["players"]["r31"]
        assert digest(args.cache / "bundle.js") == frozen["bundle"]
        for root, pins in ((paired, frozen["code"]), (rounds, frozen["helpers"])):
            assert all(digest(root / path) == pin for path, pin in pins.items()), root
        self.players = frozen["players"]
        self.transfer = run_path(str(paired / "transfer.py"))
        self.restored = run_path(str(rounds / "tap-response/compare.py"))["restored"]
        self.deadline = self.combined["deadline"]
        self.archive = Recordings(args.benchmarks)
        self.book, self.player = candidate(args, self.judge, self.r31)

    def registered(self, name, dest, summary=None):
        """Regrade each original player in its own role, including the periodic timer."""
        from panel import digest, read

        case = self.plan["games"][name]
        root = self.args.transfer / "games" / name
        result = self.transfer["recording"](root, case, REGISTRATION)
        count = self.archive.restore(root / "pictures.tar.xz", case["order"], dest)
        assert count == result["archive"]["pictures"]
        grades = {role: self.judge.measure(dest / role, case, role, self.players[role]) for role in case["order"]}
        assert result == dict(result, **self.transfer["compare"](grades))
        pin = digest(root / "result.json")
        if summary is not None:
            item = summary["games"][name]
            assert item["replay"] == digest(root / "replay.json")
            replay = read(root / "replay.json")
            assert replay["game"] == name and replay["result"] == item["result"] == pin
            for role, card in result["players"].items():
                answer = replay["replays"][role]
                assert answer["requests"] == card["ordered_requests"] and answer["matched"] == 299
                self.deadline(answer["latency"])
                for seconds, grade in card["scores"].items():
                    assert grade["points"] == summary["checkpoints"][seconds]["points"][name][role]
        for card in result["players"].values():
            assert card["steps"] == 299 and card["receipts"] == 298 and card["pictures"] == 1196
        timer = result["players"]["periodic"]["scores"]
        if name == REPAIR:
            assert pin == ORIGINAL and grades["r31"][0]["calls"] == {"skip": 299}
            assert grades["r31"][0]["scores"]["60"]["points"] == 0 and timer["60"]["points"] == 511
        source = dict(path=f"paired-controls/transfer/games/{name}/result.json", role="r31", sha256=pin,
                      archive=result["archive"]["sha256"], notebook=self.r31["notebook"], invalid=len(result["invalid"]))
        return grades["r31"], source, timer

    def play(self):
        from board_trial import record

        with TemporaryDirectory() as tmp:
            self.registered(REPAIR, Path(tmp))
        args = Namespace(**vars(self.args), build=self.args.r32, names=[REPAIR])
        record(args, self.judge, self.plan, self.player, "r32")

    def familiar_game(self, name, dest, client):
        # Reconstruct the R31 receipt with R32 answering every original request.
        row = self.familiar["game"](self.prior, self.combined, self.judge, self.archive, self.restored,
                                    self.known["games"][name], self.panel["games"][name], self.r31, client, dest)
        prior = self.receipt["games"][name]
        self.deadline(prior["replay"]["latency"])
        assert row == dict(prior, replay=dict(prior["replay"], latency=row["replay"]["latency"]))
        return dict(row, fresh=False, parent_source=prior["source"], parent=prior["scores"],
                    original_requests=prior["replay"]["requests"], first_picture=None,
                    paired=dict(first_difference=None, matched_pictures=row["pictures"]))

    def transfer_game(self, name, dest, client, summary):
        from experiment import first_change
        from panel import digest, read
        from registry import encoded
        from regrade import prefix
        from verify import replay

        before, original, timer = self.registered(name, dest, summary)
        selected, source = before, original
        if name == REPAIR:
            folder = self.args.results / name
            selected = self.restored(self.judge, self.archive, self.plan["games"][name], folder,
                                     "r32", dest, self.player)
            manifest = folder / "capture.json"
            capture = read(manifest)
            source = dict(path=f"release-label/recordings/{name}/capture.json", role="r32", sha256=digest(manifest),
                          archive=capture["archive"]["sha256"], notebook=self.player["notebook"],
                          invalid=len(capture["invalid"]))
        card, _, actions = selected
        paired = prefix(before, selected)
        split = first_change(before, selected)
        assert split is None or split > paired["matched_pictures"]
        if paired["first_difference"] is not None:
            index = paired["first_difference"] // 4 - 1
            paired.update(before=before[2][index], after=actions[index])
        answer = replay(client, self.judge, dest / source["role"], card)
        assert answer["matched"] == card["steps"] == 299 and card["pictures"] == 1196 and card["receipts"] == 298
        self.deadline(answer["latency"])
        print(name, source["role"], paired["first_difference"], split, card["scores"]["30"]["points"],
              card["scores"]["60"]["points"], answer["latency"], file=sys.stderr, flush=True)
        return dict(source=source, fresh=name == REPAIR, parent_source=original, parent=before[0]["scores"],
                    original_requests=before[0]["ordered_requests"], paired=paired, first_picture=split,
                    scores=card["scores"], timer=timer, pictures=card["pictures"], receipts=card["receipts"],
                    calls=card["calls"], actions_sha256=encoded(actions), live_ms=card["relay_ms"], replay=answer)

    def compare(self):
        from panel import digest, read

        args = self.args
        summary_file = args.transfer / "summary.json"
        summary = read(summary_file)
        assert summary["registration"] == REGISTRATION and summary["freeze"] == self.plan["freeze"]
        assert list(summary["games"]) == self.plan["names"]
        server = run_path(str(args.benchmarks / "submission-output/episode-boundaries/rehearse.py"))["server"]
        sys.path.insert(0, str(args.source))
        games = {}
        with TemporaryDirectory() as tmp:
            stage = Path(tmp).resolve() / "server"
            with server(args.source, args.kit, self.book, stage) as (client, _):
                self.judge.installed(stage, self.player)
                for name in self.known["names"] + self.plan["names"]:
                    print("Replaying", name, file=sys.stderr, flush=True)
                    with TemporaryDirectory(dir=tmp) as dest:
                        if name in self.known["games"]:
                            games[name] = self.familiar_game(name, Path(dest), client)
                        else:
                            games[name] = self.transfer_game(name, Path(dest), client, summary)
                self.judge.installed(stage, self.player)
        if args.reference:
            reference = read(args.reference)
            for name, row in games.items():
                retained = reference["games"][name]["replay"]["latency"]
                self.deadline(retained)
                row["replay"]["latency"] = retained
        totals = Counter()
        for row in games.values():
            replies = row["replay"]["matched"]
            totals.update(replayed=replies, pictures=row["pictures"], receipts=row["receipts"],
                          unchanged_replies=0 if row["fresh"] else replies, invalid=row["source"]["invalid"],
                          fresh=int(row["fresh"]), reused=int(not row["fresh"]))
        totals["maximum_ms"] = max(row["replay"]["latency"]["maximum_ms"] for row in games.values())
        assert totals["replayed"] == 4784 and totals["receipts"] == 4768 and totals["unchanged_replies"] == 4485
        repair = games[REPAIR]
        score = repair["scores"]["60"]["points"]
        timer = repair["timer"]["60"]["points"]
        paired = repair["paired"]
        opening = (paired["first_difference"] == 4 and paired["after"] == ["press_key", {"key": "Space", "hold_ms": 100}]
                   and repair["first_picture"] is not None)
        report = dict(familiar=FAMILIAR, registration=REGISTRATION, transfer=digest(summary_file),
                      previous=self.r31["notebook"], notebook=self.player["notebook"],
                      build=digest(args.r32 / "build.json"), totals=dict(totals), repair=REPAIR,
                      repair_target_met=opening and score > 0, timer_margin=score - timer, games=games)
        if args.reference:
            assert report == reference
        return report


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for field in ("benchmarks", "kit", "source", "cache", "r30", "r31", "r32", "transfer", "results"):
        parser.add_argument(field, type=lambda path: Path(path).resolve())
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--reference", type=Path, help="Require the same report and retain its verified replay timings")
    mode.add_argument("--play", dest="scratch", type=lambda path: Path(path).resolve(),
                      help="Capture one fresh PIZZAARROW minute after checking the registered original")
    parser.add_argument("--retry-invalid", action="store_true")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Run python -I -B with assertions enabled")
    args = parser.parse_args()
    if args.retry_invalid and not args.scratch:
        parser.error("--retry-invalid requires --play")
    study = Comparison(args)
    if args.scratch:
        study.play()
    else:
        result = study.compare()
        print(json.dumps(result, indent=2, allow_nan=False))
        if not result["repair_target_met"]:
            raise SystemExit("The opening or positive score target was missed")
