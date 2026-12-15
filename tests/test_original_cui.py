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

    def test_script_defaults_and_blinker_evolves_for_two_ticks(self):
        class StopAfterThirdFrame(Exception):
            pass

        horizontal = [(5, 4), (5, 5), (5, 6)]
        vertical = [(4, 5), (5, 5), (6, 5)]

        def frame(positions):
            return [
                "".join("1" if (r, c) in positions else "0" for c in range(10))
                for r in range(10)
            ]

        first = frame(horizontal)
        seed = [int(value) for row in first for value in row]
        output = io.StringIO()
        with (
            patch("lives.random.randint", side_effect=seed),
            patch("life_controller.os.system"),
            patch("time.sleep", side_effect=[None, None, StopAfterThirdFrame]) as sleep,
            contextlib.redirect_stdout(output),
        ):
            with self.assertRaises(StopAfterThirdFrame):
                runpy.run_path(str(CUI / "mkWorld.py"), run_name="__main__")

        self.assertEqual(
            output.getvalue().splitlines(),
            ["1世代", *first, "2世代", *frame(vertical), "3世代", *first],
        )
        self.assertEqual(sleep.call_args_list, [call(0.1)] * 3)

    def test_block_survives_full_tick(self):
        world, board = fixed_board([[0, 0, 0], [0, 1, 1], [0, 1, 1]])
        updated = world.go2next_generation(world.tell_around_status(board))
        self.assertEqual(board_status(updated), [[0, 0, 0], [0, 1, 1], [0, 1, 1]])


if __name__ == "__main__":
    unittest.main()
