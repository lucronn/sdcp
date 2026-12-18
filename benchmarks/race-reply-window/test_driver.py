"""Exercise the real step method with the same delivered packets and recorded GPT replies."""
from types import SimpleNamespace
from threading import Event
import unittest

from archive import Film,HERE,load
from guard import PendingDriver


class PendingRace(unittest.TestCase):
    def test_same_return_at_a_visible_finish(self):
        film=Film(HERE/'races/a/guard')
        rows={r['frame']:r for r in film.decisions}
        cutoff=next(r for r in rows.values() if r['event']['kind']=='expired')
        answers={a['id']:a for a in load(film.folder/'answers.json')}
        first=answers[cutoff['event']['finished']]
        second=answers[cutoff['event']['asked']]
        self.assertEqual(second['frame'],cutoff['frame'])

        def observation(row):
            return SimpleNamespace(image=film.jpeg(row['frame']),frame=row['frame'],info={'fps':20},
                                   held=row['held'],program=row['program'],
                                   frames=[(n/20,film.jpeg(n)) for n,h in row['strip']])

        def action(name,params):
            return SimpleNamespace(tool=name,params=params)

        for guard in (False,True):
            with self.subTest(guard=guard):
                calls=[];release=Event()
                def playback(jpeg,frame,keys,program):
                    entry=first if not calls else second
                    calls.append(frame)
                    self.assertEqual(frame,entry['frame'])
                    self.assertEqual(jpeg,film.jpeg(frame))
                    self.assertEqual((keys,program),(rows[frame]['held']['keys'],rows[frame]['program']))
                    if entry is first:
                        self.assertTrue(release.wait(10))
                    return action(*entry['move']),entry['model']
                driver=PendingDriver(playback,action,guard=guard)
                try:
                    for row in rows.values():
                        if first['frame']<=row['frame']<cutoff['frame']:
                            move=driver.step(observation(row),[])
                            self.assertEqual((move.tool,move.params),('skip',{}))
                    release.set();driver.pending.result(timeout=10)
                    move=driver.step(observation(cutoff),[])
                    self.assertEqual([move.tool,move.params],['skip',{}] if guard else first['move'])
                    self.assertEqual(driver.event['kind'],'expired' if guard else 'forwarded')
                finally:
                    release.set();driver.close()
                self.assertEqual(calls,[first['frame'],second['frame']] if guard else [first['frame']])


if __name__=='__main__':
    unittest.main()
