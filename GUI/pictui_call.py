"""Qt front end for the same World used by the terminal."""

import sys
from datetime import datetime
from pathlib import Path

from PySide6 import QtCore, QtGui
from PySide6.QtWidgets import (
    QApplication, QHBoxLayout, QLabel, QListWidget, QPushButton, QScrollArea,
    QVBoxLayout, QWidget,
)

ROOT = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
if __package__:
    from .pictbox import Ui_Dialog
    from .QLabel_Clickable import QLabel_Clickable
else:
    sys.path.insert(0, str(ROOT))
    from pictbox import Ui_Dialog
    from QLabel_Clickable import QLabel_Clickable

from lifegame.world import PATTERN_LABELS, World, initial_positions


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
        self.follow_status = QLabel(self.follow_prompt, self)
        self.follow_status.setAccessibleName("住人の追跡")
        self.follow_status.setWordWrap(True)
        self.diary = QListWidget(self)
        self.diary.setAccessibleName("観察日誌")
        self.diary.setWordWrap(True)
        self.step_button = QPushButton("1世代進める", self)
        self.run_status = QLabel(self)
        self.board = QWidget(self)
        self.board.setFixedSize(width * self.cell_size, height * self.cell_size)
        self.board_scroll = QScrollArea(self)
        self.board_scroll.setAccessibleName("盤面")
        self.board_scroll.setWidget(self.board)
        self.board_scroll.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        self._layout_controls()
        self.resize(860, 630)
        self.ui.txtLifeStatus.document().setMaximumBlockCount(1500)
        self.ui.cmbInitialData.clear()
        for pattern, label in PATTERN_LABELS.items():
            self.ui.cmbInitialData.addItem(label, pattern)
        self.pixmaps = {
            False: QtGui.QPixmap(str(ROOT / "resources" / "batsu25.png")),
            True: QtGui.QPixmap(str(ROOT / "resources" / "maru25.png")),
        }
        self.pixmaps[False] = self._muted_pixmap(self.pixmaps[False])
        self.followed_pixmap = self._outlined_pixmap(self.pixmaps[True])
        for row in range(height):
            for col in range(width):
                pos = (row, col)
                label = QLabel_Clickable(self.board)
                label.setGeometry(col * self.cell_size,
                                  row * self.cell_size,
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
        self.step_button.clicked.connect(self.step_once)
        self._refresh_controls()
        self.render()

    def _layout_controls(self):
        """Keep the play controls together and the diary beside the board."""
        status = QHBoxLayout()
        self.ui.lblWorldNoText.setText("実行回：")
        for label in (self.ui.lblWorldNoText, self.ui.lblWorldNo,
                      self.ui.lblGeneration, self.run_status):
            status.addWidget(label)
        status.addStretch()
        self.ui.chkRemovePict.setText("動画の保存後に画像を削除")
        status.addWidget(self.ui.chkRemovePict)

        controls = QHBoxLayout()
        self.ui.btnWorldTick.setText("開始")
        self.ui.btnRandomSet.setText("配置する")
        self.ui.btnReset.setText("リセット")
        self.ui.cmbInitialData.setAccessibleName("初期配置のパターン")
        for widget in (self.ui.cmbInitialData, self.ui.btnRandomSet,
                       self.ui.btnWorldTick, self.ui.btnStopPause,
                       self.step_button, self.ui.btnReset):
            controls.addWidget(widget)
        controls.addStretch()

        inspector = QWidget(self)
        inspector.setMinimumWidth(210)
        inspector.setMaximumWidth(320)
        panel = QVBoxLayout(inspector)
        panel.setContentsMargins(0, 0, 0, 0)
        panel.addWidget(QLabel("観察日誌", inspector))
        panel.addWidget(self.follow_status)
        panel.addWidget(self.diary, 3)
        label = QLabel("世界の出来事", inspector)
        label.setBuddy(self.ui.txtLifeStatus)
        panel.addWidget(label)
        self.ui.txtLifeStatus.setAccessibleName("世界の出来事")
        panel.addWidget(self.ui.txtLifeStatus, 2)

        body = QHBoxLayout()
        body.addWidget(self.board_scroll, 2)
        body.addWidget(inspector, 1)
        layout = QVBoxLayout(self)
        layout.addLayout(status)
        layout.addLayout(controls)
        layout.addLayout(body, 1)

    @staticmethod
    def _muted_pixmap(pixmap):
        """Keep the cross shape, but give live cells more visual weight."""
        muted = QtGui.QPixmap(pixmap.size())
        muted.fill(QtCore.Qt.GlobalColor.transparent)
        painter = QtGui.QPainter(muted)
        painter.setOpacity(0.30)
        painter.drawPixmap(0, 0, pixmap)
        painter.end()
        return muted

    @staticmethod
    def _outlined_pixmap(pixmap):
        """Mark the selected life by shape and contrast, not color alone."""
        selected = QtGui.QPixmap(pixmap)
        painter = QtGui.QPainter(selected)
        painter.setPen(QtGui.QPen(QtGui.QColor("white"), 3))
        bounds = selected.rect().adjusted(1, 1, -2, -2)
        painter.drawRect(bounds)
        painter.setPen(QtGui.QPen(QtGui.QColor("#20242c"), 1))
        painter.drawRect(bounds)
        painter.end()
        return selected

    def render(self):
        self.ui.lblGeneration.setText(f"{self.world.generation}世代")
        for pos, label in self.cells.items():
            resident = self.world.residents.get(pos)
            alive = resident is not None if self.active else pos in self.pending
            following = resident is not None and resident.name == self.followed_name
            label.setPixmap(self.followed_pixmap if following else self.pixmaps[alive])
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
            self.render()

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
        self._refresh_controls()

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
                self._refresh_controls()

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
            self._refresh_controls()

    def _refresh_controls(self):
        """Keep state, button labels, and available actions in sync."""
        running = self.timer.isActive()
        paused = self.active and not running
        self.step_button.setEnabled(paused)
        self.ui.btnStopPause.setText("再開" if paused else "一時停止")
        self.ui.cmbInitialData.setEnabled(not self.active)
        if self.active:
            self.run_status.setText("自動進行中" if running else "一時停止中")
        else:
            self.run_status.setText("初期配置")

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
        self._refresh_controls()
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
                # Keep cells square even if the window was resized mid-run.
                target_width, target_height = size
                height, width = frame.shape[:2]
                scale = min(target_width / width, target_height / height)
                frame_width = max(1, round(width * scale))
                frame_height = max(1, round(height * scale))
                left = (target_width - frame_width) // 2
                top = (target_height - frame_height) // 2
                fitted = cv2.resize(frame, (frame_width, frame_height))
                writer.write(cv2.copyMakeBorder(
                    fitted, top, target_height - frame_height - top,
                    left, target_width - frame_width - left, cv2.BORDER_CONSTANT,
                ))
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
