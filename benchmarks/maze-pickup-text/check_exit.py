"""Verify terrain after delaying the stair arrow in a separate matched practice session."""
from check import HERE,load,packed,picture,region,replay_window


def verify_exit(ordinary, ref, index, covered):
    branch=packed(HERE/'exit-oracle.json.gz')
    log=load(HERE/'exit-actions.json')
    assert branch['selected'] is None
    for field in ('notebook_sha256','source_sha256','practice_date'):
        assert ordinary['receipt'][field]==branch['receipt'][field]
    r=branch['receipt']
    assert r['game_s']==90 and r['wall_capped_s'] is None and not any(r[k] for k in ('agent_errors','refused','dropped'))
    a={q['frame']:q for q in ordinary['turns']}
    b={q['frame']:q for q in branch['turns']}
    start=covered[0]
    g=a[start]['grid_frames']
    controls=lambda row:[row['tool'],row['params']]
    def identity(row):
        return row['image_sha256'],controls(row)
    assert all(identity(a[f])==identity(b[f]) for f in range(ref-5*g,start,g))
    assert a[start]['image_sha256']==b[start]['image_sha256']
    first=log['overrides'][0]
    assert (first['frame'],first['original'],first['sent'])==(start,controls(a[start]),['skip',{}])
    assert a[start]['tool']=='press_key' and controls(b[start])==['skip',{}]
    assert [row['frame'] for row in log['overrides']]==list(range(start,start+65,g))
    steps=[]
    for override in log['overrides']:
        f=override['frame']
        sent=override['sent']
        assert controls(b[f])==sent
        if sent[0]=='press_key':
            board=b[f]['maze_tiles']
            player=board.index('@')
            target=player+{'ArrowUp':-30,'ArrowDown':30,'ArrowLeft':-1,'ArrowRight':1}[sent[1]['key']]
            assert f>=start+44 and target!=index and board[target]=='.'
            steps.append(f)
        else:
            assert sent==['skip',{}]
    assert steps
    t=log['ordinary_transition']
    assert t['old_floor']==a[start]['hud']['floor'] and t['new_floor']!=t['old_floor']
    assert t['last_old_frame']==covered[-1] and t['last_old_sha256']==a[covered[-1]]['image_sha256']
    assert a[covered[-1]+g]['hud']['floor']==t['new_floor']
    for f in covered:
        ro,ho,vo=picture(a[f]['image_sha256'])
        rb,hb,vb=picture(b[f]['image_sha256'])
        assert ro[index]==rb[index]=='#' and ho==hb and ro.index('>')==rb.index('>')
        assert vo[0]==vb[0]
        from terrain import MazeTerrain
        ao,_=MazeTerrain.window(vo[1],index)
        ab,_=MazeTerrain.window(vb[1],index)
        assert ao.tobytes()==ab.tobytes()
    rows=[]
    branch_covered=[]
    for f in range(ref-3*g,start+73,g):
        row=b[f]
        raw,hud,view=picture(row['image_sha256'])
        assert hud['floor']==t['old_floor'] and raw.index('>')==a[start]['maze_tiles'].index('>')
        cs=row['terrain_corrections'] or []
        rows.append(dict(row,raw=raw,corrections=cs))
        if f>=start and any(c['index']==index for c in cs): branch_covered.append(f)
        if f>covered[-1] and raw[index]=='.':
            break
    audit=replay_window(rows,index,branch_covered)
    assert audit['restored'] and audit['identical_before'] is not None
    assert steps[0]<audit['restored']
    prefix=range(g,start,g)
    return dict(stair_arrow_frame=start,same_moves_and_pictures_before=sum(f in a and f in b and identity(a[f])==identity(b[f]) for f in prefix),
                scheduled_before=len(prefix),ordinary_next_floor=t['new_floor'],original_last_room_frame=t['last_old_frame'],
                covered_images_identical=sum(a[f]['image_sha256']==b[f]['image_sha256'] for f in covered),
                covered_tile_windows_identical=len(covered),held_floor=t['old_floor'],in_room_steps=steps,verified=audit)
