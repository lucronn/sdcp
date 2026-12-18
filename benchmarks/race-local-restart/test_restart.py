"""Drive the real participant step on recorded public packets with an outstanding reply."""
from threading import Event
from types import SimpleNamespace
import unittest

from archive_check import Film,PRIOR
from restart import RestartDriver, confirms, inspect_picture


def action(tool,params):
    return SimpleNamespace(tool=tool,params=params)


class RestartCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.film=Film(PRIOR/'races/a/guard')
        cls.rows={r['frame']:r for r in cls.film.decisions}
    def ob(self,n):
        r=self.rows[n]
        return SimpleNamespace(frame=n,image=self.film.jpeg(n),frames=[(f/20,self.film.jpeg(f)) for f,h in r['strip']],
                               info={'fps':20},held=r['held'],program=r['program'],last_action={})

    def test_title_layout_needs_a_witnessed_road(self):
        op=self.ob(4);card=self.ob(476)
        self.assertEqual(inspect_picture(op.image)[0],inspect_picture(card.image)[0])
        move=lambda *args:(action('skip',{}),{})
        driver=RestartDriver(move,action,lambda _:action('press_key',{'key':'Space'}))
        try:
            op.frame=12;op.frames=[(.55,op.image),(.6,op.image)]
            self.assertNotEqual(driver.step(op,[]).tool,'press_key')
            self.assertNotEqual(driver.event['kind'],'local-restart')
        finally:driver.close()

    def test_late_arrow_and_late_restart_cannot_reach_new_attempt(self):
        for keys in (['ArrowLeft'],['Space'],[]):
            with self.subTest(keys=keys):
                release=Event()
                def delayed(*args):
                    self.assertTrue(release.wait(10))
                    return action('sequence',{'steps':[{'keys':keys,'duration_frames':2}]}),{}
                driver=RestartDriver(delayed,action,lambda _:action('press_key',{'key':'Space'}),limit=1)
                try:
                    self.assertEqual(driver.step(self.ob(468),[]).tool,'skip')
                    card=self.ob(476)
                    self.assertEqual(driver.step(card,[]).tool,'press_key')
                    self.assertEqual(driver.event['invalidated'],1)
                    repeat=self.ob(480);repeat.last_action={'ok':True,'tool':'press_key'}
                    self.assertEqual(driver.step(repeat,[]).tool,'skip')
                    self.assertEqual(driver.step(self.ob(988),[]).tool,'skip')
                    release.set();driver.pending.result(timeout=10)
                    self.assertEqual(driver.step(self.ob(992),[]).tool,'skip')
                    self.assertEqual(driver.event['discarded'],1)
                    self.assertEqual(driver.requests,1)
                finally:release.set();driver.close()

    def test_uncertain_packet_and_refused_restart(self):
        release=Event()
        def move(*args):
            release.wait(10);return action('skip',{}),{}
        d=RestartDriver(move,action,lambda _:action('press_key',{'key':'Space'}))
        try:
            d.step(self.ob(468),[])
            for variant in ('empty','gap','wrong-current'):
                c=self.ob(476)
                if variant=='empty':c.frames=[]
                elif variant=='gap':c.frames=[(473/20,c.image),(476/20,c.image)]
                else:c.frames[-1]=(476/20,self.ob(468).image)
                self.assertEqual(d.step(c,[]).tool,'skip')
            self.assertEqual(d.step(self.ob(480),[]).tool,'press_key')
            rejected=self.ob(484);rejected.last_action={'ok':False,'tool':'press_key'}
            self.assertEqual(d.step(rejected,[]).tool,'press_key')
            self.assertTrue(d.event['retry'])
        finally:release.set();d.close()


if __name__=='__main__':
    unittest.main()
