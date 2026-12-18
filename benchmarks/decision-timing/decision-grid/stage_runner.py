"""Add the same postgame accounting to either measured practice recorder."""

from hashlib import sha256
import json
from pathlib import Path
import sys

HOSTS = {
    "a89887f77ad6559cdd219d48ea77c1ea5fb983a6f1d1f3ebe86508afc0908ac7": "mac",
    "8007bb6ffcb197f67a9252150931d0ef476d7ca6e1de5cc10409f71e3b39d9a1": "linux",
}


def stage(original, output):
    raw = original.read_bytes()
    host = HOSTS[sha256(raw).hexdigest()]
    s = raw.decode()

    def edit(source, target):
        nonlocal s
        assert s.count(source) == 1, source
        s = s.replace(source, target)

    edit("import time\n", "import time\n\nfrom practice_grid import decision_grid\n")
    if host == "mac":
        s = (
            s[: s.index("def decision_grid(turns):")]
            + s[s.index("def game_receipt(") :]
        )
        edit(
            "previous=packet['last_action'], grid_frames=packet.get('grid_frames'))",
            "previous=packet['last_action'], grid_frames=packet.get('grid_frames'), fps=packet.get('fps'))",
        )
        edit(
            "            self.pending_observation['grid_frames'] = (obs_dict.get('info') or {}).get('grid_frames')\n",
            "",
        )
        edit(
            "viewport=(obs_dict['info'].get('width'), obs_dict['info'].get('height')),\n                                                fps=obs_dict['info'].get('fps'))",
            "viewport=(obs_dict['info'].get('width'), obs_dict['info'].get('height')))",
        )
    else:
        edit(
            "previous=packet['last_action'])",
            "previous=packet['last_action'], grid_frames=packet.get('grid_frames'), fps=packet.get('fps'))",
        )
        edit(
            "            row['grid_frames'] = packet.get('grid_frames')\n            hud = pictured_hud(jpeg)",
            "            hud = pictured_hud(jpeg)",
        )
        edit(
            "viewport=(obs_dict['info'].get('width'), obs_dict['info'].get('height')),\n                                                fps=obs_dict['info'].get('fps'),\n                                                grid_frames=obs_dict['info'].get('grid_frames'))",
            "viewport=(obs_dict['info'].get('width'), obs_dict['info'].get('height')))",
        )
        edit(
            "                self.pending_observation['grid_frames'] = obs_dict['info']['grid_frames']\n",
            "",
        )
        edit(
            "                rendering=rendering,\n",
            "                rendering=rendering, decision_grid=decision_grid(turns),\n",
        )
    anchor = "            self.pending_observation = {name: obs_dict[name] for name in ('image', 'frame', 'elapsed_s', 'last_action')}\n"
    edit(
        anchor,
        anchor
        + "            info = obs_dict.get('info') or {}\n            self.pending_observation.update(grid_frames=info.get('grid_frames'), fps=info.get('fps'))\n",
    )
    compile(s, str(output), "exec")
    measured = json.loads(Path(__file__).with_name("installation.json").read_bytes())[host]
    assert sha256(s.encode()).hexdigest() == measured["installed_runner"]
    output.write_text(s)


if __name__ == "__main__":
    stage(*map(Path, sys.argv[1:]))
