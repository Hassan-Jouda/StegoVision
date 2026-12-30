import sys
from pathlib import Path
from PySide6.QtCore import QTimer
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication
from ui.main_window import Studio


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setApplicationName("StegoVision")
    app.setWindowIcon(QIcon(str(Path(__file__).resolve().parent / "assets" / "studio.ico")))
    window = Studio()
    window.show()
    if len(sys.argv) == 2 and Path(sys.argv[1]).is_file():
        QTimer.singleShot(0, lambda: window.open_file(sys.argv[1]))
    sys.exit(app.exec())
