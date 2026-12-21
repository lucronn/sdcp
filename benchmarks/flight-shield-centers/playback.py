"""Read photographed flight games with both frozen shield policies and check the issued keys."""
from contextlib import contextmanager
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory


def digest(data):
    return sha256(data).hexdigest()


def sources(notebook):
    modules = {}
    for cell in json.loads(notebook.read_bytes())["cells"]:
        command, _, source = "".join(cell["source"]).partition("\n")
        if command.startswith("%%writefile "):
            name = command.removeprefix("%%writefile ")
            assert Path(name).name == name and name.endswith(".py")
            modules[name] = source
    return modules


@contextmanager
def players(books, freeze):
    with TemporaryDirectory() as directory:
        root = Path(directory)
        sys.path.insert(0, directory)
        modules = {}
        shared = {}
        try:
            for arm, book in books.items():
                assert digest(book.read_bytes()) == freeze[arm]
                files = sources(book)
                agent = files.pop("agent.py")
                assert digest(agent.encode()) == freeze[arm + "_agent"]
                if shared:
                    assert files == shared
                else:
                    shared = files
                    for name, source in files.items():
                        (root / name).write_text(source)
                path = root / (arm + "_flight.py")
                path.write_text(agent)
                spec = importlib.util.spec_from_file_location(path.stem, path)
                module = importlib.util.module_from_spec(spec)
                sys.modules[path.stem] = module
                spec.loader.exec_module(module)
                modules[arm] = module
            yield modules
        finally:
            sys.path.remove(directory)


class ReadFlight:
    def __init__(self, module, trial):
        self.actor = module.Agent()
        self.trial = trial
        self.frame = None
        self.seconds = None
        self.destination = None
        movement = self.actor.movement

        def observe(*args, shield=None):
            self.destination = shield
            return movement(*args, shield=shield)

        self.actor.movement = observe

    def read(self, row, image):
        self.destination = None
        frame, t = row["frame"], row["seconds"]
        consecutive = self.seconds is not None and .15 <= t - self.seconds <= .25
        receipt = row.get("previous") or {}
        verified = (self.frame is not None and frame == self.frame + 4 and
                    receipt.get("frame") == frame and receipt.get("ok") is True and
                    not receipt.get("error") and not receipt.get("dropped"))
        kwargs = {"verified": verified} if self.trial else {}
        choice = self.actor.choose(image, {"game_id": "asteroid_capitalist"},
                                   consecutive=consecutive, **kwargs)
        self.frame, self.seconds = frame, t
        return dict(keys=list(choice.keys), destination=self.destination,
                    rechecked=sorted(self.actor.shields.rechecked) if self.trial else [])


def keys(row):
    if row["tool"] == "sequence":
        return (row["params"]["steps"][-1].get("keys") or [])
    assert row["tool"] in ("skip", "click"), row["tool"]
    return []


def replay(folder, pictures, modules, deployed, hud, *, recheck_shields=True):
    turns = [json.loads(line) for line in (folder / "turns.jsonl").read_text().splitlines()]
    actors = {arm: ReadFlight(module, arm == "candidate" and recheck_shields) for arm, module in modules.items()}
    readings, disputed = [], []
    count = dict(verified_images=0, rechecked=0, changed_destinations=0, changed_keys=0)
    for row in turns:
        image = (pictures / (row["image_sha256"] + ".jpg")).read_bytes()
        assert digest(image) == row["image_sha256"] and len(image) == row["image_bytes"]
        count["verified_images"] += 1
        shown = hud.read_panel(hud.pictured_panel(image))
        if not shown:
            shown = hud.read_flight_menu(image)
        for key in ("cash", "ships", "menu", "cash_candidates", "cash_if_uncovered", "cash_prefix_candidates"):
            assert row.get(key) == shown.get(key), (row["frame"], key)
        assert all(row.get(k) == v for k, v in shown.items()), row["frame"]
        readings.append(dict(frame=row["frame"], seconds=row["seconds"], tool=row["tool"],
                             previous=row.get("previous"), **shown))
        a, b = (actors[arm].read(row, image) for arm in ("parent", "candidate"))
        assert keys(row) == (a if deployed == "parent" else b)["keys"], row["frame"]
        count["rechecked"] += bool(b["rechecked"])
        count["changed_destinations"] += a["destination"] != b["destination"]
        count["changed_keys"] += a["keys"] != b["keys"]
        if b["rechecked"] or a["destination"] != b["destination"] or a["keys"] != b["keys"]:
            disputed.append(dict(frame=row["frame"], seconds=row["seconds"],
                                 image=row["image_sha256"], parent=a, candidate=b))
    receipt = json.loads((folder / "practice.json").read_bytes())
    assert len(turns) == receipt["steps"] == receipt["frame_hashes"]["frames"]
    assert sum(r["image_bytes"] for r in turns) == receipt["frame_hashes"]["jpeg_bytes"]
    assert sum("agent_error" in r for r in turns) == receipt["agent_errors"]
    assert all(a["frame"] < b["frame"] for a, b in zip(turns, turns[1:]))
    assert all(r["grid_frames"] == 4 and r["fps"] == 20 for r in turns)
    grid = receipt["decision_grid"]
    observed = [r["frame"] for r in turns]
    assert observed[0] == grid["first_frame"] and observed[-1] == grid["last_frame"]
    if grid["unobserved_points"] == 0:
        assert observed == list(range(observed[0], observed[-1] + 4, 4))
    if receipt["refused"] == receipt["dropped"] == 0:
        assert all(r["previous"].get("ok") and not r["previous"].get("error") and
                   not r["previous"].get("dropped") for r in turns[1:])
    cash = hud.confirmed_flight_earnings(readings)
    assert cash == receipt["flight_earnings"]
    final = next(r for r in reversed(readings) if type(r.get("ships")) is int)
    return dict(seed=receipt["seed"], notebook=receipt["notebook_sha256"],
                steps=receipt["steps"], grid=receipt["decision_grid"], cash=cash["confirmed_dollars"],
                ships=final["ships"], last_hud=final["seconds"], raw_score=receipt["raw_score"],
                errors=receipt["agent_errors"], refused=receipt["refused"], dropped=receipt["dropped"],
                audit=count, disputed=disputed)
