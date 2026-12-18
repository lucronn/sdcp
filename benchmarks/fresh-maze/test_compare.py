"""Regression tests for receipt correlation and scored attempt boundaries."""
from copy import deepcopy
from hashlib import sha256
import unittest

from compare import attempt_results, delivery, first_difference, grid, next_room


def point(f, floor=1, food=1, charge=49, key=None):
    return dict(frame=f, seconds=f/20, grid_frames=4, image_sha256=sha256(str(f).encode()).hexdigest(),
                hud=dict(floor=floor,nutrients=food,battery=charge,score=floor*food),
                tool='press_key' if key else 'skip', params={'key':key} if key else {}, previous={})


def picture(r):
    return dict(frame=r['frame'],seconds=r['seconds'],sha256=r['image_sha256'],**r['hud'])


class ComparisonTests(unittest.TestCase):
    def test_a_common_missing_frame_prevents_a_claim_about_the_first_change(self):
        a=[point(4),point(12,key='ArrowUp')]
        b=deepcopy(a);b[1]['params']['key']='ArrowDown'
        self.assertEqual(first_difference(a,b,4,3)['status'],'observation_gap')
        self.assertEqual(first_difference(a[:1],b[:1],4,1)['status'],'identical_decisions')
        self.assertEqual(first_difference(a[:1],b[:1],4,3)['status'],'same_observed_prefix')

    def test_picture_and_delivery_must_belong_to_the_compared_input(self):
        a=[point(4,key='ArrowUp'),point(8)]
        b=deepcopy(a);b[0]['params']['key']='ArrowLeft'
        ack=dict(tool='press_key',ok=True,run_frame=5,received_frame=6,frame=8)
        a[1]['previous']=ack
        b[1]['previous']=ack | {'received_frame':4}
        c=first_difference(a,b,4,2)
        self.assertEqual((c['frame'],c['before']['accepted'],c['selected']['accepted']),(4,True,False))
        b[0]['image_sha256']='0'*64
        self.assertEqual(first_difference(a,b,4,2)['status'],'different_pictures')
        b[0]['image_sha256']=None
        self.assertEqual(first_difference(a,b,4,2)['status'],'missing_source_hash')
        self.assertFalse(delivery(a[0],None)['accepted'])
        late = a[1] | {'frame':12, 'previous':ack | {'frame':12}}
        self.assertFalse(delivery(a[0],late)['accepted'])

    def test_attempt_depth_and_peak_use_their_own_pictures(self):
        rows=[point(4,charge=50),point(8,2,1,30),point(12,2,2,0,key='r'),point(16,2,2,0),point(20,charge=50)]
        rows[3]['previous']=dict(tool='press_key',ok=True,run_frame=13,received_frame=13,frame=16)
        a=dict(ordinal=1,first_observed_frame=4,origin='first_opening',status='depleted',opening=picture(rows[0]),
               peak=picture(rows[2]),depletion=picture(rows[2]))
        b=dict(ordinal=2,first_observed_frame=20,origin='verified_restart',status='open',opening=picture(rows[4]),
               peak=picture(rows[4]),restart=dict(issued_frame=12,acknowledged_frame=16))
        receipt=dict(maze_attempts=[a,b])
        first,last=attempt_results(receipt,rows)
        self.assertEqual((first['deepest']['frame'],first['peak']['frame'],last['status']),(8,12,'open'))
        self.assertTrue(last['chain_verified'])
        rows[3]['previous']['dropped']=True
        self.assertFalse(attempt_results(receipt,rows)[1]['chain_verified'])

    def test_the_requested_grid_counts_missing_leading_and_trailing_frames(self):
        rows=[point(8),point(12)]
        result=grid(dict(game='blarglike',steps=2,minutes=1/60),rows)
        self.assertEqual(result['missing_frames'],[4,16])
        with self.assertRaises(ValueError):
            grid(dict(game='blarglike',steps=2,minutes=1/60),rows[::-1])

    def test_charge_after_divergence_cannot_be_credited_to_a_different_attempt(self):
        rows=[point(4,3,4,10), point(8,3,4,0), point(12,4,4,40)]
        for row in rows:
            row['observed_board']='#'*597+'@.>'
        focus=dict(frame=4,floor=3,exit_target=36)
        receipt=dict(maze_attempts=[dict(first_observed_frame=4),dict(first_observed_frame=12)])
        self.assertEqual(next_room(receipt,rows,focus)['status'],'pictured_depletion')
        rows[1]['observed_board']=''
        self.assertEqual(next_room(receipt,rows,focus)['status'],'attempt_ended')
        receipt['maze_attempts'].pop()
        self.assertTrue(next_room(receipt,rows,focus)['met_exit_target'])
