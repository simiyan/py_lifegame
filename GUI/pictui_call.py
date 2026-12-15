"""Qt front end for the same World used by the terminal."""

import sys
from datetime import datetime
from pathlib import Path

from PySide6 import QtCore, QtGui
from PySide6.QtWidgets import (
    QApplication, QLabel, QListWidget, QPushButton, QWidget,
)

ROOT = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
if __package__:
    from .pictbox import Ui_Dialog
    from .QLabel_Clickable import QLabel_Clickable
else:
    sys.path.insert(0, str(ROOT))
    from pictbox import Ui_Dialog
    from QLabel_Clickable import QLabel_Clickable

from lifegame.world import World, initial_positions


class WorldUI(QWidget):
    cell_size = 25
    follow_prompt = "追跡：開始後に住人をクリック"

    def __init__(self, width=20, height=20, parent=None, capture_root=None):
        super().__init__(parent)
        self.world = World(width, height)
        self.pending = set()
        self.active = False
        self.capture_dir = None
        self.capture_root = Path(capture_root or "my_life_diary")
        self.cells = {}
        self.followed_name = None
        self._last_observation: tuple[int, int, str] | None = None
        self.ui = Ui_Dialog()
        self.ui.setupUi(self)
        self.setWindowTitle("ライフゲーム")
        self.resize(max(450, width * self.cell_size + 20),
                    height * self.cell_size + 265)
        self.follow_status = QLabel(self.follow_prompt, self)
        self.follow_status.setAccessibleName("住人の追跡")
        self.follow_status.setGeometry(10, 61, 410, 24)
        self.ui.txtLifeStatus.move(self.ui.txtLifeStatus.x(), 88)
        diary_title = QLabel("観察日誌", self)
        diary_title.setGeometry(10, 160, 300, 20)
        self.diary = QListWidget(self)
        self.diary.setAccessibleName("観察日誌")
        self.diary.setGeometry(10, 181, 411, 64)
        self.ui.txtLifeStatus.document().setMaximumBlockCount(1500)
        self.ui.cmbInitialData.clear()
        self.ui.cmbInitialData.addItem("ランダム", "random")
        self.ui.cmbInitialData.addItem("ブリンカー", "blinker")
        self.ui.btnRandomSet.setText("初期配置")
        self.pixmaps = {
            False: QtGui.QPixmap(str(ROOT / "resources" / "batsu25.png")),
            True: QtGui.QPixmap(str(ROOT / "resources" / "maru25.png")),
        }
        for row in range(height):
            for col in range(width):
                pos = (row, col)
                label = QLabel_Clickable(self)
                label.setGeometry(10 + col * self.cell_size,
                                  250 + row * self.cell_size,
                                  self.cell_size, self.cell_size)
                label.clicked.connect(lambda pos=pos: self.cell_clicked(pos))
                self.cells[pos] = label

        self.timer = QtCore.QTimer(self)
        self.timer.setInterval(100)
        self.timer.timeout.connect(self.game_tick)
        self.ui.btnWorldTick.clicked.connect(self.start)
        self.ui.btnRandomSet.clicked.connect(self.set_pattern)
        self.ui.btnStopPause.clicked.connect(self.pause_resume)
        self.ui.btnReset.clicked.connect(self.reset)
        self.ui.btnStopPause.setEnabled(False)
        self.step_button = QPushButton("1世代進める", self)
        self.step_button.setGeometry(320, 158, 100, 23)
        self.step_button.clicked.connect(self.step_once)
        self._refresh_step_button()
        self.render()

    def render(self):
        self.ui.lblGeneration.setText(f"{self.world.generation}世代")
        for pos, label in self.cells.items():
            resident = self.world.residents.get(pos)
            alive = resident is not None if self.active else pos in self.pending
            label.setPixmap(self.pixmaps[alive])
            label.setToolTip(
                f"{resident.name}（{resident.born_at}世代に誕生）" if resident else ""
            )

    def cell_clicked(self, pos):
        """Edit the seed before Start or follow a live resident afterwards.

        Args:
            pos: Clicked cell as a (row, column) pair.
        """
        if not self.active:
            self.toggle_cell(pos)
            return

        resident = self.world.residents.get(pos)
        if resident is not None and resident.name != self.followed_name:
            self.diary.clear()
            self._last_observation = None
            self.followed_name = resident.name
            self.follow_status.setText(
                f"追跡中：{resident.name}（{resident.born_at}世代に誕生）"
            )

    def toggle_cell(self, pos):
        if not self.active:
            self.pending.symmetric_difference_update({pos})
            self.render()

    def set_pattern(self):
        if self.active:
            return
        try:
            self.pending = initial_positions(self.world.width, self.world.height,
                                             self.ui.cmbInitialData.currentData())
        except ValueError as error:
            self.ui.txtLifeStatus.append(str(error))
            return
        self.render()

    def start(self):
        if self.active:
            return
        self.world.seed(self.pending)
        self.active = True
        self.ui.lblWorldNo.setText(str(int(self.ui.lblWorldNo.text()) + 1))
        self.ui.btnWorldTick.setEnabled(False)
        self.ui.btnRandomSet.setEnabled(False)
        self.ui.btnStopPause.setEnabled(True)
        self.capture_dir = self.capture_root / datetime.now().strftime("%Y-%m-%d_%H-%M-%S-%f")
        try:
            self.capture_dir.mkdir(parents=True)
        except OSError as error:
            self.ui.txtLifeStatus.append(f"画像保存を開始できません: {error}")
            self.capture_dir = None
        self.render()
        self.timer.start()
        self._refresh_step_button()

    def game_tick(self):
        if not self.active:
            return
        events = self.world.step()
        self.render()
        for event in events:
            if event.action != "生存" or event.name == self.followed_name:
                message = event.message()
                if event.action != "生存":
                    self.ui.txtLifeStatus.append(message)
                if event.name == self.followed_name:
                    self._record_observation(self.world.generation, message)
                    if event.action == "死亡":
                        self.followed_name = None
                        message += "／追跡終了"
                    self.follow_status.setText(
                        f"{self.world.generation}世代：{message}"
                    )
        if self.capture_dir:
            path = self.capture_dir / f"{self.world.generation:09d}.jpg"
            if not self.grab().save(str(path)):
                self.ui.txtLifeStatus.append(f"画像を保存できません: {path.name}")
                # Keep any previously captured images available for export.
                self.timer.stop()
                self._refresh_step_button()

    def _record_observation(self, generation: int, message: str) -> None:
        """Add an event or extend the last identical adjacent entry.

        Args:
            generation: Tick at which the event occurred.
            message: Name, outcome, and reason, without a cell reference.
        """
        previous = self._last_observation
        start = generation
        if previous and previous[1] + 1 == generation and previous[2] == message:
            start = previous[0]
            self.diary.item(self.diary.count() - 1).setText(
                f"{start}〜{generation}世代：{message}"
            )
        else:
            self.diary.addItem(f"{generation}世代：{message}")
            self.diary.scrollToBottom()
        self._last_observation = (start, generation, message)

    def pause_resume(self):
        if self.active:
            if self.timer.isActive():
                self.timer.stop()
            else:
                self.timer.start()
            self._refresh_step_button()

    def _refresh_step_button(self):
        """Allow manual steps only after starting and while paused."""
        self.step_button.setEnabled(self.active and not self.timer.isActive())

    def step_once(self):
        """Advance using the usual tick without restarting automatic play."""
        if self.active and not self.timer.isActive():
            self.game_tick()

    def reset(self):
        self.timer.stop()
        self.ui.txtLifeStatus.clear()
        message = self.save_video()
        self.world = World(self.world.width, self.world.height)
        self.pending.clear()
        self.followed_name = None
        self.follow_status.setText(self.follow_prompt)
        self.diary.clear()
        self._last_observation = None
        self.active = False
        self.capture_dir = None
        self.ui.btnWorldTick.setEnabled(True)
        self.ui.btnRandomSet.setEnabled(True)
        self.ui.btnStopPause.setEnabled(False)
        self._refresh_step_button()
        self.render()
        if message:
            self.ui.txtLifeStatus.append(message)

    def save_video(self):
        if self.capture_dir is None:
            return None
        images = sorted(self.capture_dir.glob("*.jpg"))
        if not images:
            return None
        try:
            import cv2
        except ImportError:
            return f"動画保存にはOpenCVが必要です。画像は保持: {self.capture_dir}"
        path = self.capture_dir / "lifegame.mp4"
        size = (500, 636)
        writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"),
                                 10.0, size)
        if not writer.isOpened():
            writer.release()
            return f"動画を保存できません。画像は保持: {self.capture_dir}"
        try:
            for image in images:
                frame = cv2.imread(str(image))
                if frame is None:
                    return f"一部の画像を読み込めません。画像は保持: {self.capture_dir}"
                writer.write(cv2.resize(frame, size))
        except cv2.error as error:
            return f"動画保存に失敗しました。画像は保持: {error}"
        finally:
            writer.release()
        # Encoder success is checked before honoring the user's cleanup checkbox.
        capture = cv2.VideoCapture(str(path))
        try:
            decodable, _ = capture.read()
            counted = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
        finally:
            capture.release()
        if not decodable or counted != len(images):
            return f"動画の検証に失敗しました。画像は保持: {self.capture_dir}"
        if self.ui.chkRemovePict.isChecked():
            for image in images:
                image.unlink()
        return f"動画を保存しました: {path}"


def main():
    app = QApplication(sys.argv)
    window = WorldUI()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
