"""Regression tests for the original, pre-resident terminal version.

Run from the repository root: python -m unittest discover -s tests -v
"""

import contextlib
import io
import runpy
import sys
import unittest
from itertools import product
from pathlib import Path
from unittest.mock import call, patch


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
    with patch("lives.random.randint", side_effect=values) as randint:
        board = world.summon_lives()
        if randint.call_args_list != [call(0, 1)] * len(values):
            raise AssertionError("Expected one binary random draw per cell")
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

    def test_neighbor_count_matches_reference_on_small_boards(self):
        # The reference scans the entire board, without the controller's offsets
        # or its boundary handling. Asymmetric and sparse layouts detect mistakes
        # that can leave the count unchanged on an all-live board.
        for height, width in ((1, 1), (1, 3), (3, 1), (2, 3), (3, 2), (3, 3)):
            for bits in product((0, 1), repeat=height * width):
                rows = [bits[i:i + width] for i in range(0, len(bits), width)]
                world, board = fixed_board(rows)
                for r, c in product(range(height), range(width)):
                    expected = sum(
                        value
                        for rr, row in enumerate(rows)
                        for cc, value in enumerate(row)
                        if max(abs(rr - r), abs(cc - c)) == 1
                    )
                    pos = r, c
                    with self.subTest(shape=(height, width), bits=bits, pos=pos):
                        self.assertEqual(
                            world.hear_status(world.calc_around_places(pos), board, pos),
                            expected,
                        )

    def test_controller_counts_neighbors_for_every_cell_before_applying_tick(self):
        world, board = fixed_board([[1, 0, 1], [1, 1, 0]])
        with patch.object(world, "hear_status", wraps=world.hear_status) as hear:
            world.tell_around_status(board)
        visited = [call.args[2] for call in hear.call_args_list]
        self.assertCountEqual(visited, list(product(range(2), range(3))))

    def test_generation_applies_all_pending_states(self):
        world, board = fixed_board([[1, 0, 1], [0, 1, 0]])
        for row in board:
            for cell in row.values():
                cell.change_status(0 if cell.tell_status() else 3)
        world.go2next_generation(board)
        self.assertEqual(board_status(board), [[0, 1, 0], [1, 0, 1]])

    def test_terminal_renders_the_generation_and_rows(self):
        world, board = fixed_board([[1, 0, 1], [0, 1, 0]])
        for platform, command in (("nt", "cls"), ("posix", "clear")):
            with self.subTest(platform=platform):
                output = io.StringIO()
                with (
                    patch("life_controller.os.name", platform),
                    patch("life_controller.os.system") as system,
                    contextlib.redirect_stdout(output),
                ):
                    world.checkLivesStatus(board, 7)
                system.assert_called_once_with(command)
                self.assertEqual(output.getvalue().splitlines(), ["7世代", "101", "010"])

    def test_script_defaults_and_repeats_frames(self):
        class StopAfterSecondFrame(Exception):
            pass

        seed = [int(index // 10 == index % 10) for index in range(100)]
        output = io.StringIO()
        with (
            patch("lives.random.randint", side_effect=seed),
            patch("life_controller.os.system"),
            patch("time.sleep", side_effect=[None, StopAfterSecondFrame]) as sleep,
            contextlib.redirect_stdout(output),
        ):
            with self.assertRaises(StopAfterSecondFrame):
                runpy.run_path(str(CUI / "mkWorld.py"), run_name="__main__")

        lines = output.getvalue().splitlines()
        self.assertEqual(len(lines), 22)
        self.assertEqual(lines[0], "1世代")
        self.assertEqual(
            lines[1:11], ["0" * i + "1" + "0" * (9 - i) for i in range(10)]
        )
        self.assertEqual(lines[11], "2世代")
        # Do not bless the current all-dead second board.
        self.assertEqual([call.args for call in sleep.call_args_list], [(0.1,), (0.1,)])

    # The controller currently counts neighbors but never calls change_status.
    @unittest.expectedFailure
    def test_block_should_survive_full_tick__known_defect(self):
        world, board = fixed_board([[0, 0, 0], [0, 1, 1], [0, 1, 1]])
        updated = world.go2next_generation(world.tell_around_status(board))
        self.assertEqual(board_status(updated), [[0, 0, 0], [0, 1, 1], [0, 1, 1]])


if __name__ == "__main__":
    unittest.main()
