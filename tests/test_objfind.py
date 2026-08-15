import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from romhack_tools import objfind
from romhack_tools.genesis import load, disasm

ROMS = os.path.join(os.path.dirname(__file__), "..", "..", "sonic-genealogy", "roms")


class TestObjFind(unittest.TestCase):
    def _best_table(self, path):
        data = load(path)
        insns = disasm(data)
        cands = objfind.table_candidates(data, insns)
        self.assertTrue(cands, f"no table in {path}")
        t, size, n, score = cands[0]
        self.assertEqual(size, 4, f"expected 4-byte table in {path}")
        self.assertGreater(score, 0.2, f"weak prologue score in {path}")
        return data, t, size, n

    def test_s1_final_conveyor_owner(self):
        data, t, size, n = self._best_table(
            os.path.join(ROMS, "s1-final-built.bin"))
        owners = objfind.owners(data, t, size, n, 0x16480)
        self.assertEqual(owners[0][0], 0x68)

    def test_simon_wai_conveyor_owner(self):
        data, t, size, n = self._best_table(
            os.path.join(ROMS, "s2-simon-wai.bin"))
        owners = objfind.owners(data, t, size, n, 0x01CC0E)
        self.assertEqual(owners[0][0], 0x72)

    def test_sep14_conveyor_owner(self):
        data, t, size, n = self._best_table(
            os.path.join(ROMS, "s2-sep14.md"))
        owners = objfind.owners(data, t, size, n, 0x0236CA)
        self.assertEqual(owners[0][0], 0x72)

    def test_retail_conveyor_owner(self):
        data, t, size, n = self._best_table(
            os.path.join(ROMS, "s2-retail.bin"))
        owners = objfind.owners(data, t, size, n, 0x028990)
        self.assertEqual(owners[0][0], 0x72)


if __name__ == "__main__":
    unittest.main()
