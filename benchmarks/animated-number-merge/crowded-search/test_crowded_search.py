"""An interrupted horizon must not influence the returned direction."""
import ctypes
from pathlib import Path
import subprocess
import tempfile
import unittest


class CrowdedSearchTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import merge_board
        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        root = Path(cls.temp.name)
        source = Path(merge_board.__file__).resolve().parent
        helper = root / "limits.c"
        helper.write_text("""#include "merge_board.c"
int limited(const void *t, uint64_t b, unsigned n) { return choose_direction(t,b,n); }
int at_depth(const void *t, uint64_t b, unsigned depth) {
    struct search *s = calloc(1, sizeof(*s));
    s->table = t;
    s->remaining = UINT32_MAX;
    int d = root_direction(s,b,depth);
    free(s);
    return d;
}
""")
        lib = root / "limits.so"
        subprocess.run(["cc", "-std=c11", "-O3", "-shared", "-fPIC", "-I", str(source),
                        str(helper), "-o", str(lib)], check=True)
        cls.lib = ctypes.CDLL(str(lib))
        cls.lib.sdcp_merge_table_bytes.restype = ctypes.c_size_t
        size = cls.lib.sdcp_merge_table_bytes()
        cls.table = ctypes.create_string_buffer(size)
        cls.lib.sdcp_merge_prepare.argtypes = (ctypes.c_void_p, ctypes.c_size_t)
        assert cls.lib.sdcp_merge_prepare(cls.table, size)
        for name in ("limited", "at_depth"):
            getattr(cls.lib, name).argtypes = (ctypes.c_void_p, ctypes.c_uint64, ctypes.c_uint)

    def test_partial_extension_keeps_completed_four_moves(self):
        # Alternating ranks give the search multiple root moves and spawn locations.
        ranks = (2, 3, 1, 0, 4, 1, 2, 3, 4, 5, 2, 0, 5, 7, 3, 0)
        board = sum(v << (4*i) for i,v in enumerate(ranks))
        choice = self.lib.at_depth(self.table, board, 4)
        self.assertGreaterEqual(choice, 0)
        for limit in (0, 1, 7):
            self.assertEqual(self.lib.limited(self.table, board, limit), choice)
        self.assertEqual(self.lib.limited(self.table, board, 2**31),
                         self.lib.at_depth(self.table, board, 5))

    def test_open_boards_keep_standard_search(self):
        board = 1 | 2 << 4
        self.assertEqual(self.lib.limited(self.table, board, 24000),
                         self.lib.at_depth(self.table, board, 3))
