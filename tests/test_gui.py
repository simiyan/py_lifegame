import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
try:
    from PySide6.QtWidgets import QApplication
except ImportError:
    QApplication = None

from lifegame.world import World, initial_positions


@unittest.skipIf(QApplication is None, "GUI dependencies are not installed")
class GuiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_gui_tracks_the_same_residents_as_the_terminal_engine(self):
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
                independent = World(5, 5)
                independent.seed(initial_positions(5, 5, "blinker"))
                center = window.world.residents[(2, 2)]
                left = window.world.residents[(2, 1)]
                output = []
                for _ in range(2):
                    output.extend(e.message() for e in independent.step()
                                  if e.action != "生存")
                    window.game_tick()
                    self.assertEqual(independent.residents, window.world.residents)
                    self.assertEqual(independent.render(), window.world.render())
                self.assertIs(window.world.residents[(2, 2)], center)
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
