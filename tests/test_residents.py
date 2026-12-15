import subprocess
import sys
import unittest
from itertools import product
from pathlib import Path

from lifegame.world import World, initial_positions
from lifegame.residents import next_state


class ResidentTests(unittest.TestCase):
    def test_blinker_rebirth_creates_new_resident(self):
        world = World(5, 5)
        world.seed({(2, 1), (2, 2), (2, 3)})
        left = world.residents[(2, 1)]
        center = world.residents[(2, 2)]

        events = world.step()
        self.assertEqual(set(world.residents), {(1, 2), (2, 2), (3, 2)})
        death = next(e for e in events if e.name == left.name)
        self.assertEqual((death.action, death.reason), ("死亡", "過疎"))
        self.assertFalse(hasattr(death, "position"))
        self.assertNotIn((2, 1), world.residents)
        self.assertIs(world.residents[(2, 2)], center)

        world.step()
        self.assertEqual(set(world.residents), {(2, 1), (2, 2), (2, 3)})
        self.assertIs(world.residents[(2, 2)], center)
        reborn = world.residents[(2, 1)]
        self.assertIsNot(reborn, left)
        self.assertNotEqual(reborn.name, left.name)
        self.assertEqual(reborn.born_at, 2)

    def test_block_keeps_all_original_residents_at_boundary(self):
        world = World(4, 4)
        world.seed({(0, 0), (0, 1), (1, 0), (1, 1)})
        old = world.residents.copy()
        world.step()
        self.assertEqual(set(world.residents), set(old))
        for pos, resident in old.items():
            self.assertIs(world.residents[pos], resident)

    def test_conway_rules(self):
        for occupied in (False, True):
            for neighbors in range(9):
                alive, reason = next_state(occupied, neighbors)
                self.assertEqual(alive, neighbors == 3 or occupied and neighbors == 2)
        self.assertEqual(next_state(True, 4), (False, "過密"))

    def test_small_boards_match_an_independent_fixed_boundary_rule(self):
        for height, width in ((1, 1), (1, 3), (3, 1), (2, 3), (3, 2), (3, 3)):
            positions = list(product(range(height), range(width)))
            for bits in product((False, True), repeat=len(positions)):
                occupied = {pos for pos, bit in zip(positions, bits) if bit}
                expected = set()
                for row, col in positions:
                    count = sum(max(abs(rr-row), abs(cc-col)) == 1 for rr, cc in occupied)
                    if count == 3 or count == 2 and (row, col) in occupied:
                        expected.add((row, col))
                world = World(width, height)
                world.seed(occupied)
                world.step()
                with self.subTest(size=(height, width), bits=bits):
                    self.assertEqual(set(world.residents), expected)

    def test_glider_translates_one_cell_diagonally_after_four_generations(self):
        world = World(8, 6)
        start = initial_positions(8, 6, "glider")
        self.assertEqual(start, {(2, 4), (3, 5), (4, 3), (4, 4), (4, 5)})
        world.seed(start)
        for _ in range(4):
            world.step()
        self.assertEqual(set(world.residents), {(r + 1, c + 1) for r, c in start})

    def test_glider_requires_room_for_its_initial_shape(self):
        self.assertEqual(len(initial_positions(3, 3, "glider")), 5)
        for width, height in ((2, 3), (3, 2)):
            with self.subTest(width=width, height=height):
                with self.assertRaisesRegex(ValueError, "グライダーには3×3以上"):
                    initial_positions(width, height, "glider")

    def test_cli(self):
        entry = Path(__file__).resolve().parents[1] / "CUI" / "mkWorld.py"
        result = subprocess.run(
            [sys.executable, str(entry), "--pattern", "blinker",
             "--steps", "2", "--interval", "0", "--show-survivors"],
            check=True, capture_output=True, encoding="utf-8", timeout=5,
        )
        self.assertIn("2世代", result.stdout)
        for word in ("誕生", "死亡（過疎）", "生存（維持）"):
            self.assertIn(word, result.stdout)


if __name__ == "__main__":
    unittest.main()
