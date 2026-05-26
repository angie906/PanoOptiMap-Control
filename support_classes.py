from PyQt6 import QtCore
from PyQt6.QtCore import Qt, QSize, pyqtSignal
from PyQt6.QtGui import QPainter, QBrush, QColor
from PyQt6.QtWidgets import QWidget, QDialog, QVBoxLayout, QLabel, QPushButton, QTextEdit
import style_sheet as ss


class FlashDevice:
    def __init__(self):
        self.mfg = ''
        self.mfg_id = 0
        self.lmfg_id = 0
        self.dev = 0
        self.dev_id = 0
        self.ldev_id = 0
        self.size_mbit = 0
        self.type = ''
        self.num_sectors = 0
        self.sector_arr = []


class NotesDialog(QDialog):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Notes for the Experiment")
        self.setGeometry(300, 200, 300, 150)

        self.notes = ""

        layout = QVBoxLayout()
        self.label = QLabel("Insert here any notes or comments about the experiment <b>(optional)</b>:")
        self.text_edit = QTextEdit()
        self.text_edit.setFixedSize(300, 100)
        self.text_edit.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.save_button = QPushButton("Save")

        layout.addWidget(self.label)
        layout.addWidget(self.text_edit, alignment=Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.save_button)
        self.setLayout(layout)

        ss.style(self)

        self.save_button.clicked.connect(self.save_notes)

    def save_notes(self):
        self.notes = self.text_edit.toPlainText()
        self.text_edit.clear()
        self.accept()


class QToggleSwitch(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(40, 20)
        self.checked = False
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def mousePressEvent(self, event):
        self.checked = not self.checked
        self.update()
        self.toggled.emit(self.checked)

    def paintEvent(self, event):
        # Drawing the switch
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        # Background
        if self.checked:
            painter.setBrush(QBrush(QColor(0, 200, 0)))
        else:
            painter.setBrush(QBrush(QColor(200, 0, 0)))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(0, 0, self.width(), self.height(), self.height() / 2, self.height() / 2)
        # Handle
        painter.setBrush(QBrush(QColor(255, 255, 255)))
        if self.checked:
            painter.drawEllipse(self.width() - self.height(), 0, self.height(), self.height())
        else:
            painter.drawEllipse(0, 0, self.height(), self.height())

    def sizeHint(self):
        return QSize(60, 30)

    toggled = QtCore.pyqtSignal(bool)


if __name__ == '__main__':
    from PyQt6.QtWidgets import QApplication

    app = QApplication([])

    gui = NotesDialog()
    gui.show()

    app.exec()