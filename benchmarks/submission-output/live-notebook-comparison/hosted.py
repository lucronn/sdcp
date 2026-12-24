"""Run two unchanged released notebooks separately and together in the public maze."""
from pathlib import Path
import sys

from install import install
from measure import measure

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'public-roster/hosted-linux'))
import prepare

SELECTED = dict(release='pictured-hop-player',
                notebook='fb184860d97e0cb088fa64047704091700e839dff8bca69f405e422f5de4559f',
                source='36ef6ff3c157ce1a4120eeb79f5d1e0b522a78ffe4bf9bc28da4305f16279f84')
PARENT = '5179f24b0d4e0d64fd04cc714d7ee3dce7f82ae7506ceff3c6677c38bce3e1b8'

if __name__ == '__main__':
    root = Path(sys.argv[1]).resolve()
    root.mkdir(parents=True)
    staged = root / 'staged'
    prepare.stage(staged, notebook_release=SELECTED)
    source, kit, current = staged/'source', staged/'kit', staged/'sdcp-contest.ipynb'
    parent = staged/'parent.ipynb'
    url = 'https://github.com/lucronn/sdcp/releases/download/pictured-column-player/sdcp-contest.ipynb'
    parent.write_bytes(prepare.verified(prepare.fetch(url), PARENT, parent.name))
    for role, book in [('selected', current), ('parent', parent)]:
        measure(root, 'ubuntu-maze-' + role, source, kit, book, 'blarglike')
    install(source)
    measure(root, 'ubuntu-maze-paired', source, kit, current, 'blarglike', second=parent)
