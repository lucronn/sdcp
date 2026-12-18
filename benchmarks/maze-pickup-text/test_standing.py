"""Run the same guard tests and a prolonged visible message against the revised reader."""
from copy import deepcopy
import unittest
from check import region
from check_standing import Reader
import test_terrain


class PersistentControls(test_terrain.TerrainTests):
    reader_type=Reader

    def test_continue_while_current_pixels_match_and_abandon_a_changed_surface(self):
        reader=self.reader_type()
        for row in self.sequence:
            reader.resolve(**row)
        row=deepcopy(self.sequence[-1])
        for _ in range(40):
            self.advance(row)
            self.assertEqual(reader.resolve(**row)[428],'.')
            self.assertEqual(reader.changes[0]['reference_frame'],1284)
        size,original=row['view']
        x,y=428%30*24,428//30*24
        board=original.copy()
        wall=region(original,row['cells'].index('#'))
        board.paste(wall.crop((0,10,24,24)),(x,y+10))
        row['view']=size,board
        self.advance(row)
        self.assertEqual(reader.resolve(**row)[428],'#')
        self.assertFalse(reader.changes or reader.covered)

    @staticmethod
    def advance(row):
        row['frame']+=row['cadence']
        for name in ('frame','run_frame','received_frame'):
            row['receipt'][name]+=row['cadence']


if __name__=='__main__':
    unittest.main()
