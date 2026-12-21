"""Recompute the two preregistered CPU savings, startup limit and exact-action checks."""
from statistics import median

def score(data):
    summary={}
    for s,pairs in data['cases'].items():
        side=int(s);turns={3:22,4:59}[side]; assert len(pairs)==data['pairs']
        series={name:{role:[] for role in ('parent','candidate')} for name in ('reader_ns','participant_ns','first_elapsed_ns')}
        all_match=True
        for i,pair in enumerate(pairs):
            assert pair['order']==(['parent','candidate'] if i%2==0 else ['candidate','parent'])
            for role,game in pair['players'].items():
                rows=game['rows']
                assert len(rows)==turns and game['wire']==data['wire']
                if data['os']=='Linux':assert not any(game['fonts'].values())
                all_match &= all(r['match'] for r in rows)
                for name in ['reader_ns','participant_ns']:
                    series[name][role].append(sum(r[name] for r in rows))
                assert all(0<r['reader_ns']<=r['participant_ns'] and r['elapsed_ns']>0 for r in rows)
                series['first_elapsed_ns'][role].append(rows[0]['elapsed_ns'])
            both=pair['players']
            assert [r['jpeg'] for r in both['parent']['rows']]==[r['jpeg'] for r in both['candidate']['rows']]
        timing={}
        for name,roles in series.items():
            before,after=[median(roles[role]) for role in ('parent','candidate')]
            timing[name]=dict(parent_ms=before/1e6,candidate_ms=after/1e6,savings=1-after/before,
                              paired_wins=sum(a>b for a,b in zip(roles['parent'],roles['candidate'],strict=True)))
        gates=dict(reader_cpu=timing['reader_ns']['savings']>=.20,participant_cpu=timing['participant_ns']['savings']>=.10,
                   startup=timing['first_elapsed_ns']['savings']>=-.15,actions=all_match)
        summary[s]=dict(turns=turns,timing=timing,gates=gates,passed=all(gates.values()))
    assert set(summary)=={'3','4'}
    return dict(boards=summary,qualified_for_live=(data['os']=='Linux' and data['pairs']==9 and data['profiles']['met_archive_criteria'] and all(b['passed'] for b in summary.values())))
