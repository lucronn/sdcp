"""Add the impulse-flight policy to a participant source checkout."""
from pathlib import Path
import shutil


def replace(path, old, new):
    source=path.read_text()
    if source.count(old) != 1:
        raise ValueError(f"Expected one integration point in {path.name}")
    path.write_text(source.replace(old,new))


def integrate(staged):
    here=Path(__file__).resolve().parent
    shutil.copyfile(here/"flap_flight.py",staged/"flap_flight.py")
    agent=staged/"agent.py"
    replace(agent, "        self.columns = ColumnGame() if column_rules(controls, goal) else None",
            "        from flap_flight import FlapFlight, flap_key\n"
            "        key = flap_key(controls, goal)\n"
            "        self.flap = FlapFlight(key, controls) if key else None\n"
            "        if self.flap:\n            return\n"
            "        self.columns = ColumnGame() if column_rules(controls, goal) else None")
    replace(agent,"        if self.columns:\n            return self.columns.decide",
            "        if self.flap:\n            return self.flap.decide(obs, game_thumbnail, component_boxes, locate_game_label)\n"
            "        if self.columns:\n            return self.columns.decide")
    build=staged/"build_submission.py"
    replace(build,"    thrust = Path(", "    flap = Path(__file__).with_name('flap_flight.py').read_text(encoding='utf-8')\n    thrust = Path(")
    replace(build,"            code_cell('thrust-flight',", "            code_cell('flap-flight', '%%writefile flap_flight.py\\n' + flap),\n            code_cell('thrust-flight',")


if __name__=="__main__":
    import sys
    integrate(Path(sys.argv[1]))
