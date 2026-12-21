from types import SimpleNamespace
import unittest

from agent import CrossingRoutes


def board(at, flower=False):
    cells = ['#']*600
    cells[31:35] = list('...>')
    cells[at] = '@'
    if flower:
        cells[32] = 'f'
    return cells


class CrossingRouteTests(unittest.TestCase):
    def setUp(self):
        self.routes = CrossingRoutes()
        self.frame = 0
        self.show(None,0,0,0,False)

    def show(self,visit,at,food,charge,flower=False,key='ArrowRight',clean=True,target=None):
        self.frame += 4
        obs = SimpleNamespace(frame=self.frame,info={'grid_frames':4},
                              last_action={'frame':self.frame,'ok':clean,'tool':'press_key' if key else 'skip'})
        self.routes.last_reply=key
        hud={'nutrients':food,'battery':charge,'floor':visit[0][0] if visit else 1}
        hud['score']=food*hud['floor']
        self.routes.observe(visit,board(at,flower),hud,obs,visit is not None,target)

    def visit(self,floor):
        return ((floor,''.join(board(31,True))),None,2,10)

    def completed(self):
        visit=self.visit(2)
        self.show(visit,31,2,10,True)
        self.show(visit,31,3,20)
        self.show(visit,32,3,19)
        self.show(visit,33,3,18)
        self.show(self.visit(3),31,3,17,True)
        return self.routes.rooms[visit[0]][0]

    def test_prices_and_follows_a_completed_crossing_from_another_starting_charge(self):
        path=self.completed()
        self.assertEqual(self.routes.priced(path,5),12)
        self.assertEqual(self.routes.priced(path,48),46)
        self.assertEqual(self.routes.priced([(None,None,-1)],1),-1)
        retry=self.visit(2)
        self.show(retry,31,5,5,True,target=12)
        self.assertEqual(self.routes.key(),'ArrowRight')
        self.show(retry,31,6,15,target=12)
        self.assertEqual(self.routes.key(),'ArrowRight')
        self.show(retry,32,6,14,target=12)
        self.assertEqual(self.routes.key(),'ArrowRight')

    def test_a_missed_receipt_and_an_unexpected_charge_end_the_recalled_path(self):
        self.completed()
        retry=self.visit(2)
        self.show(retry,31,5,5,True,target=12)
        self.show(retry,31,6,14,target=12)
        self.assertIsNone(self.routes.key())
        self.show(self.visit(3),31,5,10,True)
        self.show(self.visit(2),31,5,5,True,target=12)
        self.assertEqual(self.routes.key(),'ArrowRight')
        self.show(self.routes.visit,31,5,5,True,clean=False,target=12)
        self.assertIsNone(self.routes.key())

    def test_an_unconfirmed_pickup_cannot_create_a_route(self):
        floor=self.visit(2)
        self.show(floor,31,2,10,True,key=None)
        self.show(floor,31,3,20,key=None)
        self.assertIsNone(self.routes.steps)

    def test_charge_sufficient_for_the_target_and_different_pictures_use_normal_policy(self):
        self.completed()
        self.show(self.visit(2),31,5,9,True,target=5)
        self.assertIsNone(self.routes.key())
        self.show(self.visit(3),31,5,10,True)
        self.show(self.visit(2),31,5,5,True,target=12)
        self.show(self.routes.visit,31,5,5,False,target=12)
        self.assertIsNone(self.routes.key())
