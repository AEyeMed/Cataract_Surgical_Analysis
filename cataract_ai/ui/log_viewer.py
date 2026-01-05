from PyQt6.QtWidgets import QWidget, QVBoxLayout, QTextEdit
from PyQt6.QtCore import QTimer
import os

class LogViewer(QWidget):
    """A widget to display application logs in real-time."""
    def __init__(self):
        super().__init__()
        self.init_ui()
        self.log_file = "logs/app.log"
        self.last_position = 0
        
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_logs)
        self.timer.start(1000) # Update every second

    def init_ui(self):
        """Initializes the UI components of the log viewer."""
        layout = QVBoxLayout(self)
        self.log_display = QTextEdit()
        self.log_display.setReadOnly(True)
        self.log_display.setStyleSheet("""
            QTextEdit {
                background-color: #1e1e1e;
                color: #d4d4d4;
                font-family: Consolas, monospace;
                border: 1px solid #333;
            }
        """)
        layout.addWidget(self.log_display)

    def update_logs(self):
        """Reads and displays new log entries from the log file."""
        if not os.path.exists(self.log_file):
            return

        with open(self.log_file, 'r') as f:
            f.seek(self.last_position)
            new_logs = f.read()
            if new_logs:
                self.log_display.append(new_logs)
                self.last_position = f.tell()