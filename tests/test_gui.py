import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
try:
    from PySide6.QtWidgets import QApplication, QPushButton
except ImportError:
    QApplication = None



@unittest.skipIf(QApplication is None, "GUI dependencies are not installed")
class GuiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def start_blinker(self, root):
        """Start the deterministic fixture through the Qt controls."""
        from GUI.pictui_call import WorldUI

        window = WorldUI(5, 5, capture_root=root)
        self.addCleanup(window.close)
        window.ui.cmbInitialData.setCurrentIndex(1)
        window.ui.btnRandomSet.click()
        window.ui.btnWorldTick.click()
        window.ui.btnStopPause.click()
        return window

    def test_followed_center_keeps_its_identity_across_ticks(self):
        """A stable survivor retains its name and shows why it lives."""
        with tempfile.TemporaryDirectory() as root:
            window = self.start_blinker(root)
            center = window.world.residents[(2, 2)].name
            window.cells[(2, 2)].clicked.emit()
            self.assertIn(center, window.follow_status.text())
            window.cells[(0, 0)].clicked.emit()
            for generation in (1, 2):
                window.game_tick()
                message = window.follow_status.text()
                self.assertIn(f"{generation}世代", message)
                self.assertIn(f"{center}: 生存（維持）", message)
            self.assertNotIn("生存", window.ui.txtLifeStatus.toPlainText())

    def test_following_ends_at_death_and_does_not_adopt_a_rebirth(self):
        """Death stays visible; a later life at that address is not selected."""
        with tempfile.TemporaryDirectory() as root:
            window = self.start_blinker(root)
            old = window.world.residents[(2, 1)].name
            window.cells[(2, 1)].clicked.emit()
            window.game_tick()
            message = window.follow_status.text()
            self.assertIn(f"{old}: 死亡（過疎）", message)
            self.assertIn("追跡終了", message)
            window.game_tick()
            new = window.world.residents[(2, 1)].name
            self.assertNotEqual(new, old)
            self.assertEqual(window.follow_status.text(), message)
            window.cells[(2, 1)].clicked.emit()
            self.assertIn(new, window.follow_status.text())
            window.ui.btnReset.click()
            self.assertNotIn(new, window.follow_status.text())

    def test_diary_starts_on_selection_and_groups_identical_ticks(self):
        """Do not backfill; combine adjacent equal observations."""
        with tempfile.TemporaryDirectory() as root:
            window = self.start_blinker(root)
            window.game_tick()
            center = window.world.residents[(2, 2)].name
            window.cells[(2, 2)].clicked.emit()
            self.assertEqual(window.diary.count(), 0)
            window.game_tick()
            self.assertEqual(
                window.diary.item(0).text(), f"2世代：{center}: 生存（維持）"
            )
            window.cells[(2, 2)].clicked.emit()
            window.game_tick()
            self.assertEqual(window.diary.count(), 1)
            self.assertEqual(
                window.diary.item(0).text(), f"2〜3世代：{center}: 生存（維持）"
            )

    def test_diary_retains_death_until_a_new_resident_is_selected(self):
        """A rebirth in the same cell does not alter the old diary."""
        with tempfile.TemporaryDirectory() as root:
            window = self.start_blinker(root)
            old = window.world.residents[(2, 1)].name
            window.cells[(2, 1)].clicked.emit()
            window.game_tick()
            death = f"1世代：{old}: 死亡（過疎）"
            self.assertEqual(window.diary.item(0).text(), death)
            window.game_tick()
            self.assertEqual(window.diary.count(), 1)
            self.assertEqual(window.diary.item(0).text(), death)
            new = window.world.residents[(2, 1)].name
            window.cells[(2, 1)].clicked.emit()
            self.assertEqual(window.diary.count(), 0)
            window.game_tick()
            self.assertEqual(window.diary.item(0).text(), f"3世代：{new}: 死亡（過疎）")
            window.ui.btnReset.click()
            self.assertEqual(window.diary.count(), 0)

    def test_step_button_only_advances_a_paused_world(self):
        """Use the public controls without starting the clock on a step."""
        from GUI.pictui_call import WorldUI

        with tempfile.TemporaryDirectory() as root:
            window = WorldUI(5, 5, capture_root=root)
            self.addCleanup(window.close)
            step = window.step_button
            self.assertFalse(step.isEnabled())
            step.click()
            self.assertEqual(window.world.generation, 0)

            window.ui.cmbInitialData.setCurrentIndex(1)
            window.ui.btnRandomSet.click()
            window.ui.btnWorldTick.click()
            self.assertTrue(window.timer.isActive())
            self.assertFalse(step.isEnabled())
            step.click()
            self.assertEqual(window.world.generation, 0)

            window.ui.btnStopPause.click()
            self.assertTrue(step.isEnabled())
            self.assertEqual(window.world.generation, 0)
            old = window.world.residents[(2, 1)].name
            window.cells[(2, 1)].clicked.emit()
            for generation in (1, 2):
                step.click()
                self.assertEqual(window.world.generation, generation)
                self.assertFalse(window.timer.isActive())
            self.assertNotEqual(window.world.residents[(2, 1)].name, old)
            self.assertEqual(window.diary.count(), 1)
            self.assertEqual(window.diary.item(0).text(), f"1世代：{old}: 死亡（過疎）")
            self.assertEqual(len(list(Path(root).glob("*/*.jpg"))), 2)

            window.ui.btnStopPause.click()
            self.assertTrue(window.timer.isActive())
            self.assertFalse(step.isEnabled())
            window.ui.btnReset.click()
            self.assertFalse(step.isEnabled())
            self.assertFalse(window.timer.isActive())
            self.assertEqual(window.world.generation, 0)

    def test_capture_failure_pauses_without_removing_existing_frames(self):
        """A save error leaves the world paused and keeps earlier captures."""
        with tempfile.TemporaryDirectory() as root:
            window = self.start_blinker(root)
            window.ui.btnStopPause.click()
            window.game_tick()
            first_frame = window.capture_dir / "000000001.jpg"
            saved_bytes = first_frame.read_bytes()
            with patch.object(window, "grab") as grab:
                grab.return_value.save.return_value = False
                window.game_tick()
            self.assertFalse(window.timer.isActive())
            self.assertTrue(window.step_button.isEnabled())
            self.assertIn("画像を保存できません", window.ui.txtLifeStatus.toPlainText())
            self.assertEqual(first_frame.read_bytes(), saved_bytes)

    def test_controls_explain_available_actions(self):
        """Show the current state and the next action in Japanese."""
        from GUI.pictui_call import WorldUI

        with tempfile.TemporaryDirectory() as root:
            window = WorldUI(5, 5, capture_root=root)
            self.addCleanup(window.close)
            self.assertEqual(window.run_status.text(), "初期配置")
            self.assertEqual(window.ui.btnWorldTick.text(), "開始")
            window.ui.btnWorldTick.click()
            self.assertEqual(window.run_status.text(), "自動進行中")
            self.assertEqual(window.ui.btnStopPause.text(), "一時停止")
            window.ui.btnStopPause.click()
            self.assertEqual(window.run_status.text(), "一時停止中")
            self.assertEqual(window.ui.btnStopPause.text(), "再開")
            window.step_button.click()
            self.assertEqual(window.run_status.text(), "一時停止中")
            window.ui.btnReset.click()
            self.assertEqual(window.run_status.text(), "初期配置")

    def test_small_window_keeps_board_and_observer_reachable(self):
        """Scrolling the board never pushes the controls or diary off screen."""
        from GUI.pictui_call import WorldUI

        with tempfile.TemporaryDirectory() as root:
            window = WorldUI(capture_root=root)
            self.addCleanup(window.close)
            window.show()
            window.resize(580, 400)
            self.app.processEvents()
            last_cell = window.cells[(19, 19)]
            window.board_scroll.ensureWidgetVisible(last_cell, 0, 0)
            viewport = window.board_scroll.viewport()
            corner = last_cell.mapTo(viewport, last_cell.rect().bottomRight())
            self.assertTrue(viewport.rect().contains(corner))
            buttons = [button for button in window.findChildren(QPushButton)
                       if button.text() == "1世代進める"]
            self.assertEqual(buttons, [window.step_button])
            self.assertLess(window.step_button.geometry().bottom(),
                            window.board_scroll.geometry().top())
            for widget in (window.diary, window.step_button):
                point = widget.mapTo(window, widget.rect().bottomRight())
                self.assertTrue(window.rect().contains(point))

    def test_following_marks_the_resident_not_the_address(self):
        """The outline appears immediately and disappears at death."""
        with tempfile.TemporaryDirectory() as root:
            window = self.start_blinker(root)
            cell = window.cells[(2, 1)]
            normal = cell.pixmap().toImage()
            cell.clicked.emit()
            self.assertNotEqual(cell.pixmap().toImage(), normal)
            window.step_button.click()
            window.step_button.click()
            self.assertEqual(cell.pixmap().toImage(), normal)
            self.assertIn("追跡終了", window.follow_status.text())

    def test_glider_matches_cli_at_start_and_after_four_manual_steps(self):
        from GUI.pictui_call import WorldUI

        with tempfile.TemporaryDirectory() as root:
            window = WorldUI(8, 6, capture_root=root)
            self.addCleanup(window.close)
            index = window.ui.cmbInitialData.findData("glider")
            self.assertGreaterEqual(index, 0)
            self.assertEqual(window.ui.cmbInitialData.itemText(index), "グライダー")
            window.ui.cmbInitialData.setCurrentIndex(index)
            window.ui.btnRandomSet.click()
            self.assertEqual(len(window.pending), 5)
            window.ui.btnWorldTick.click()
            window.ui.btnStopPause.click()
            initial = window.world.render().splitlines()
            for _ in range(4):
                window.step_button.click()
            cli = subprocess.run(
                [sys.executable, str(Path(__file__).resolve().parents[1] / "CUI" / "mkWorld.py"),
                 "--width", "8", "--height", "6", "--pattern", "glider",
                 "--steps", "4", "--interval", "0"],
                check=True, capture_output=True, encoding="utf-8", timeout=5,
            )
            lines = cli.stdout.splitlines()
            self.assertEqual(lines[1:7], initial)
            last = lines.index("4世代")
            self.assertEqual(window.ui.lblGeneration.text(), "4世代")
            self.assertEqual(lines[last + 1:last + 7], window.world.render().splitlines())

    def test_gui_matches_actual_cli_for_three_frames(self):
        from GUI.pictui_call import WorldUI

        with tempfile.TemporaryDirectory() as root:
            window = WorldUI(5, 5, capture_root=root)
            try:
                window.show()
                self.app.processEvents()
                self.assertFalse(window.pixmaps[True].isNull())
                self.assertFalse(window.pixmaps[False].isNull())
                window.cells[(0, 0)].clicked.emit()
                self.assertIn((0, 0), window.pending)
                window.ui.cmbInitialData.setCurrentIndex(1)
                window.ui.btnRandomSet.click()
                window.ui.btnWorldTick.click()
                window.ui.btnStopPause.click()
                self.assertFalse(window.timer.isActive())
                cli = subprocess.run(
                    [sys.executable, str(Path(__file__).resolve().parents[1] / "CUI" / "mkWorld.py"),
                     "--width", "5", "--height", "5", "--pattern", "blinker",
                     "--steps", "2", "--interval", "0"],
                    check=True, capture_output=True, encoding="utf-8", timeout=5,
                )
                sections = re.split(r"(?m)^(\d+世代)\n", cli.stdout)
                self.assertEqual(sections[0], "")
                self.assertEqual(sections[1::2], ["0世代", "1世代", "2世代"])
                center = window.world.residents[(2, 2)]
                left = window.world.residents[(2, 1)]
                output = []
                alive = window.pixmaps[True].toImage()
                dead = window.pixmaps[False].toImage()
                for step, (header, body) in enumerate(zip(sections[1::2], sections[2::2])):
                    if step:
                        window.game_tick()
                    self.assertEqual(window.ui.lblGeneration.text(), header)
                    rows = []
                    for r in range(5):
                        row = []
                        for c in range(5):
                            img = window.cells[(r, c)].pixmap().toImage()
                            self.assertTrue(img == alive or img == dead)
                            row.append("1" if img == alive else "0")
                        rows.append("".join(row))
                    lines = body.splitlines()
                    self.assertEqual(rows, lines[:5])
                    output.extend(lines[5:])
                    self.assertIs(window.world.residents[(2, 2)], center)
                    if step == 1:
                        self.assertNotIn((2, 1), window.world.residents)
                self.assertNotEqual(window.world.residents[(2, 1)].name, left.name)
                self.assertEqual(window.ui.txtLifeStatus.toPlainText().splitlines(), output)
                self.assertIn(center.name, window.cells[(2, 2)].toolTip())
                self.assertEqual(len(list(Path(root).glob("*/*.jpg"))), 2)
                window.ui.btnReset.click()
                self.assertEqual(window.world.residents, {})
                self.assertEqual(window.world.generation, 0)
                self.assertFalse(window.active)
                try:
                    import cv2
                except ImportError:
                    self.assertFalse(list(Path(root).glob("*/*.mp4")))
                else:
                    videos = list(Path(root).glob("*/*.mp4"))
                    self.assertEqual(len(videos), 1)
                    result = cv2.VideoCapture(str(videos[0]))
                    try:
                        self.assertTrue(result.read()[0])
                    finally:
                        result.release()
            finally:
                window.close()
