"""Regression tests for the original, pre-resident terminal version.

Run from the repository root: python -m unittest discover -s tests -v
"""

import contextlib
import io
import runpy
import sys
import unittest
from pathlib import Path
from unittest.mock import patch


CUI = Path(__file__).resolve().parents[1] / "CUI"
sys.path.insert(0, str(CUI))
try:
    from life_controller import controller
    from lives import life
finally:
    sys.path.pop(0)


def board_status(board):
    return [[cell.tell_status() for cell in row.values()] for row in board]


def fixed_board(rows):
    world = controller(len(rows[0]), len(rows))
    values = [value for row in rows for value in row]
    with patch("lives.random.randint", side_effect=values):
        board = world.summon_lives()
    return world, board


class OriginalTerminalTests(unittest.TestCase):
    def test_rectangular_world_and_initial_states(self):
        rows = [[1, 0, 1], [0, 1, 0]]
        _, board = fixed_board(rows)
        self.assertEqual(board_status(board), rows)
        self.assertEqual(board[1][2].tell_place(), (1, 2))

    def test_all_neighbor_counts_and_both_starting_states(self):
        for current in (0, 1):
            for neighbors in range(9):
                with self.subTest(current=current, neighbors=neighbors):
                    with patch("lives.random.randint", return_value=current):
                        cell = life(0, 0, "auto")
                    expected = int(neighbors == 3 or (current == 1 and neighbors == 2))
                    next_value, _ = cell.change_status(neighbors)
                    self.assertEqual(next_value, expected)
                    self.assertEqual(cell.tell_status(), current)
                    cell.my_life_tick()
                    self.assertEqual(cell.tell_status(), expected)

    def test_interior_counts_eight_neighbors_not_itself(self):
        world, board = fixed_board([[1, 1, 1], [1, 1, 1], [1, 1, 1]])
        pos = (1, 1)
        self.assertEqual(world.hear_status(world.calc_around_places(pos), board, pos), 8)

    def test_corner_does_not_wrap_around(self):
        world, board = fixed_board([[1, 0, 1], [0, 1, 0], [1, 0, 1]])
        for pos in ((0, 0), (0, 2), (2, 0), (2, 2)):
            with self.subTest(pos=pos):
                self.assertEqual(
                    world.hear_status(world.calc_around_places(pos), board, pos), 1
                )

    def test_generation_applies_all_pending_states(self):
        world, board = fixed_board([[1, 0]])
        board[0][0].change_status(0)
        board[0][1].change_status(3)
        self.assertEqual(board_status(board), [[1, 0]])
        world.go2next_generation(board)
        self.assertEqual(board_status(board), [[0, 1]])

    def test_terminal_renders_the_generation_and_rows(self):
        world, board = fixed_board([[1, 0, 1], [0, 1, 0]])
        output = io.StringIO()
        with patch("life_controller.os.system"), contextlib.redirect_stdout(output):
            world.checkLivesStatus(board, 7)
        self.assertEqual(output.getvalue().splitlines(), ["7世代", "101", "010"])

    def test_script_entrypoint_initial_shape_and_interval(self):
        class StopAfterFirstFrame(Exception):
            pass

        output = io.StringIO()
        with (
            patch("lives.random.randint", return_value=1),
            patch("life_controller.os.system"),
            patch("time.sleep", side_effect=StopAfterFirstFrame) as sleep,
            contextlib.redirect_stdout(output),
        ):
            with self.assertRaises(StopAfterFirstFrame):
                runpy.run_path(str(CUI / "mkWorld.py"), run_name="__main__")
        self.assertEqual(output.getvalue().splitlines(), ["1世代"] + ["1" * 10] * 10)
        sleep.assert_called_once_with(0.1)

    # The controller currently counts neighbors but never calls change_status.
    @unittest.expectedFailure
    def test_block_should_survive_full_tick__known_defect(self):
        world, board = fixed_board([[0, 0, 0], [0, 1, 1], [0, 1, 1]])
        expected = board_status(board)
        updated = world.go2next_generation(world.tell_around_status(board))
        self.assertEqual(board_status(updated), expected)


if __name__ == "__main__":
    unittest.main()
