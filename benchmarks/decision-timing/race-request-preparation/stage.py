"""Stage the local CLI change against either installed practice-report version."""
import difflib
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys


def replace(text,before,after):
    if text.count(before)!=1:
        raise ValueError('Practice runner has changed around '+before)
    return text.replace(before,after)


def stage(project,destination,builder):
    original=(project/'practice_notebook.py').read_text()
    updated=original
    line=next(s for s in updated.splitlines() if s.startswith('def run_games(port, games,'))
    updated=replace(updated,line,line.removesuffix('):')+', reuse_tool_catalog=False):')
    updated=replace(updated,"    gateway.clients[gateway.server_names[0]] = relay.Client('127.0.0.1', ports=[port])",
                    """    client = relay.Client('127.0.0.1', ports=[port])
    if reuse_tool_catalog:
        from practice_tool_catalog import attach_catalog
        attach_catalog(client)
    gateway.clients[gateway.server_names[0]] = client""")
    begin="                observers = run_games(port, games, timings=timings,"
    updated=replace(updated,begin,
                    """                client_options = {'reuse_tool_catalog': True} if getattr(args, 'reuse_tool_catalog', False) else {}
"""+begin)
    option='maze_motion' if 'maze_motion=getattr(args' in updated else 'cave_digs'
    before=f"{option}=getattr(args, '{option}', False))"
    updated=replace(updated,before,before[:-1]+', **client_options)')
    line="        receipt['evidence_directory'] = str(witness.folder.relative_to(output))"
    updated=replace(updated,line,"""        if getattr(args, 'reuse_tool_catalog', False):
            receipt['practice_request_builder'] = 'reuse-tool-catalog'
"""+line)
    line="        write_json(output/'practice.json', circuit)"
    updated=replace(updated,line,"""        if getattr(args, 'reuse_tool_catalog', False):
            circuit['practice_request_builder'] = 'reuse-tool-catalog'
"""+line)
    line="        parser.add_argument('--hash-frames', action='store_true',"
    updated=replace(updated,line,"""        parser.add_argument('--reuse-tool-catalog', action='store_true',
                            help='Reuse identical serialized tool descriptions in local practice.')
"""+line)
    compile(updated,'practice_notebook.py','exec')
    destination.mkdir()
    for path in project.iterdir():
        if path.name in ('practice_notebook.py','practice_tool_catalog.py'):
            continue
        if (path.is_file() and path.suffix in ('.py','.c','.so')) or path.name in ('practice_assets','tests','official'):
            (destination/path.name).symlink_to(path.resolve())
    out=destination/'practice_notebook.py'
    out.write_text(updated)
    shutil.copyfile(builder,destination/'practice_tool_catalog.py')
    patch=''.join(difflib.unified_diff(original.splitlines(True),updated.splitlines(True),
                                       'a/practice_notebook.py','b/practice_notebook.py'))
    (destination.parent/'practice-catalog.patch').write_text(patch)
    digest=lambda b:sha256(b).hexdigest()
    (destination.parent/'stage.json').write_text(json.dumps(dict(
        original=digest(original.encode()),runner=digest(updated.encode()),builder=digest(builder.read_bytes())),indent=2)+'\n')


if __name__=='__main__':stage(*map(Path,sys.argv[1:]))
