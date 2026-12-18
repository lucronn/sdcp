"""Exercise uncertainty and real wall controls using the original March pictures."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from PIL import ImageChops

from check import HERE, OLD, packed, picture, region
from terrain import MazeTerrain
sys.path.insert(0,str(HERE/'reproduce'))
from maze_terrain_evidence import TerrainEvidence


class TerrainTests(unittest.TestCase):
    reader_type=MazeTerrain
    @classmethod
    def setUpClass(cls):
        rows = packed(OLD/'march-selected.json.gz')['decisions']
        cls.rows = [r for r in rows if r['frame'] in (1280,1284,1288)]
        assert len(cls.rows)==3

    def setUp(self):
        self.sequence=[]
        for row in self.rows:
            raw,hud,view=picture(row['image_sha256'])
            self.sequence.append(dict(view=view,cells=list(raw),hud=dict(hud),frame=row['frame'],
                                      cadence=row['grid_frames'],receipt=deepcopy(row['previous'])))

    def run_sequence(self):
        reader=self.reader_type()
        for entry in self.sequence:
            actual = reader.resolve(**entry)
        return actual, reader

    def test_actual_line_appears_in_another_tile_row(self):
        shift=5
        for entry in self.sequence:
            size,im=entry['view']
            entry['view']=size,ImageChops.offset(im,0,shift*24)
            cells=entry['cells']
            entry['cells']=cells[-30*shift:]+cells[:-30*shift]
        actual,reader=self.run_sequence()
        self.assertEqual(reader.changes,[dict(index=428+30*shift,reference_frame=1284,raw='#',value='.')])
        self.assertEqual(actual[428+30*shift],'.')

    def test_line_over_new_genuine_wall_preserves_the_wall(self):
        current=self.sequence[-1]
        size,original=current['view']
        target=428
        # Preserve the top of the message. Replace the exposed portion using a pictured wall.
        real_wall=current['cells'].index('#')
        wall=region(original,real_wall)
        board=original.copy()
        left,top=target%30*24,target//30*24
        board.paste(wall.crop((0,10,24,24)),(left,top+10))
        current['view']=size,board
        actual,reader=self.run_sequence()
        self.assertEqual(actual[target],'#')
        self.assertEqual(reader.changes,[])

    def test_no_line_and_insufficient_history(self):
        current=self.sequence[-1]
        current['view']=self.sequence[-2]['view']
        self.assertEqual(self.run_sequence()[1].changes,[])
        self.setUp()
        del self.sequence[0]
        self.assertEqual(self.run_sequence()[1].changes,[])

    def test_preserve_current_resources_player_and_exit(self):
        for symbol in ('b','f','@','>'):
            with self.subTest(symbol=symbol):
                self.setUp()
                cells=self.sequence[-1]['cells']
                if symbol in '@>':
                    cells[cells.index(symbol)]='.'
                cells[428]=symbol
                actual,reader=self.run_sequence()
                self.assertEqual(actual[428],symbol)
                self.assertEqual(reader.changes,[])

    def test_broken_sequence_discards_reference(self):
        for failure in ('gap','viewport','floor','stairs','ambiguous_player','missing_hud','bad_score',
                        'no_gain','bad_receipt','late_receipt','dropped','replaced','notice','unavailable'):
            with self.subTest(failure=failure):
                self.setUp()
                row=self.sequence[-1]
                hud=row['hud']
                receipt=row['receipt']
                if failure=='gap':
                    self.sequence=self.sequence[:1]+self.sequence[2:]
                elif failure=='viewport': row['view']=(1024,768),row['view'][1]
                elif failure=='floor':
                    hud['floor']+=1
                    hud['score']=hud['floor']*hud['nutrients']
                elif failure=='stairs':
                    cells=row['cells']
                    cells[cells.index('>')]='.'
                    cells[cells.index('.')]='>'
                elif failure=='ambiguous_player': row['cells'][1]='@'
                elif failure=='missing_hud': row['hud']={}
                elif failure=='bad_score': hud['score']+=1
                elif failure=='no_gain': hud['battery']=self.sequence[-2]['hud']['battery']
                elif failure=='bad_receipt': receipt['ok']=False
                elif failure=='late_receipt': receipt['received_frame']=row['frame']+1
                elif failure=='unavailable': row['view']=None
                else: receipt[failure]=True
                actual,reader=self.run_sequence()
                self.assertEqual(actual[428],'#')
                self.assertEqual(reader.changes,[])

    def test_identical_picture_on_the_next_decision_is_checked_again(self):
        next_row=deepcopy(self.sequence[-1])
        next_row['frame']+=4
        for name in ('frame','run_frame','received_frame'):
            next_row['receipt'][name]+=4
        self.sequence.append(next_row)
        actual,reader=self.run_sequence()
        self.assertEqual(actual[428],'.')
        self.assertEqual(reader.changes[0]['reference_frame'],1284)

    def test_save_only_original_jpegs_around_a_confirmed_change(self):
        rows=[r for r in packed(OLD/'march-selected.json.gz')['decisions'] if 1276<=r['frame']<=1296]
        with TemporaryDirectory() as directory:
            dest=Path(directory)
            evidence=TerrainEvidence(dest)
            reader=self.reader_type()
            records=[]
            for r in rows:
                digest=r['image_sha256']
                path=next(p for p in (HERE/'pictures'/(digest+'.jpg'),OLD/'pictures'/(digest+'.jpg')) if p.is_file())
                raw,hud,view=picture(digest)
                cells=reader.resolve(view,list(raw),hud,r['frame'],r['grid_frames'],r['previous'])
                sample=SimpleNamespace(cells=''.join(cells),frame=r['frame'],floor=hud['floor'],cadence=r['grid_frames'],image=path.read_bytes())
                records.extend(evidence.observe(sample,view[0],r['previous'],reader.changes))
                if r['frame']==1284:
                    self.assertFalse((dest/'terrain-pictures').exists())
            self.assertEqual([p['role'] for p in records],['before']*3+['covered']*2+['floor_again'])
            self.assertEqual({p['frame'] for p in records},{r['frame'] for r in rows})
            self.assertEqual({p['sha256'] for p in records},{sha256(p.read_bytes()).hexdigest() for p in (dest/'terrain-pictures').iterdir()})
            self.assertEqual(evidence.observe(None,None,{},[]),[])
            self.assertFalse(evidence.recent or evidence.pending)


if __name__=='__main__':
    unittest.main()
