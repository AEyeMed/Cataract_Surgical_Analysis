# ui/styles.py

DARK_THEME = """
    QMainWindow, QWidget {
        background-color: #2b2b2b;
        color: white;
    }
    Qwidget {
        color: #f0f0f0;
        font-size: 11px;
    }
    QPushButton {
        background-color: #3a3a3a;
        color: white;
        border: 1px solid #666;
        padding: 8px;
        border-radius: 4px;
    }
    QPushButton:hover {
        background-color: #4a4a4a;
    }
    QPushButton:pressed {
        background-color: #2a2a2a;
    }
    QPushButton:disabled {
        background-color: #2a2a2a;
        color: #666666;
    }

    QCheckBox::indicator {
        width: 18px;
        height: 18px;
    }
    QComboBox {
        background-color: #3a3a3a;
        border: 1px solid #4a4a4a;
        border-radius: 4px;
        padding: 5px;
        color: white;
    }
    QComboBox QAbstractItemView {
                    background-color: #555;          /* match combo box background */
                    color: #f0f0f0;                 /* readable text color */
                    selection-background-color: #4a86e8;  /* highlight selected item */
    }
    QSlider::groove:horizontal {
        background: #3a3a3a;
        height: 8px;
        border-radius: 4px;
    }
    QSlider::handle:horizontal {
        background: #4a86e8;
        width: 16px;
        margin: -4px 0;
        border-radius: 8px;
    }
    QSlider::handle:horizontal:hover {
        background: #5a96f8;
    }
    QGroupBox {
        border: 1px solid #4a4a4a;
        border-radius: 6px;
        margin-top: 12px;
        padding-top: 12px;
        font-weight: bold;
    }
    QGroupBox::title {
        subcontrol-origin: margin;
        left: 10px;
        padding: 0 5px;
    }
    QTabWidget::pane {
        border: 1px solid #4a4a4a;
        border-radius: 4px;
        background-color: #2b2b2b;
    }
    QTabBar::tab {
        background: #3a3a3a;
        color: white;
        padding: 8px 16px;
        border-top-left-radius: 4px;
        border-top-right-radius: 4px;
        margin-right: 2px;
    }
    QTabBar::tab:selected {
        background: #4a86e8;
    }
    QTabBar::tab:hover:!selected {
        background: #4a4a4a;
    }
    QProgressBar {
        border: 1px solid #4a4a4a;
        border-radius: 4px;
        text-align: center;
        background-color: #2a2a2a;
    }
    QProgressBar::chunk {
        background-color: #4a86e8;
        border-radius: 3px;
    }
    QTextEdit {
        background-color: #1e1e1e;
        color: #d4d4d4;
        border: 1px solid #3a3a3a;
        border-radius: 4px;
        padding: 8px;
        font-family: 'Consolas', 'Monaco', monospace;
        font-size: 11px;
    }
    QScrollBar:vertical {
        background: #2a2a2a;
        width: 12px;
        border-radius: 6px;
    }
    QScrollBar::handle:vertical {
        background: #4a4a4a;
        border-radius: 6px;
        min-height: 20px;
    }
    QScrollBar::handle:vertical:hover {
        background: #5a5a5a;
    }
    QScrollBar:horizontal {
        background: #2a2a2a;
        height: 12px;
        border-radius: 6px;
    }
    QScrollBar::handle:horizontal {
        background: #4a4a4a;
        border-radius: 6px;
        min-width: 20px;
    }
"""


DARK_THEME2 = """
            QMainWindow {
                background-color: #2b2b2b;
            }
            QWidget {
                color: #f0f0f0;
                font-size: 11px;
            }
            QGroupBox {
                background-color: #3c3c3c;
                border: 1px solid #555;
                border-radius: 6px;
                margin-top: 10px;
                font-weight: bold;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
            QPushButton {
                background-color: #555;
                border: 1px solid #666;
                padding: 8px;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #666;
            }
            QPushButton:pressed {
                background-color: #444;
            }
            QPushButton:disabled {
                background-color: #444;
                color: #888;
            }
            QSlider::groove:horizontal {
                border: 1px solid #444;
                height: 4px;
                background: #333;
                margin: 2px 0;
                border-radius: 2px;
            }
            QSlider::handle:horizontal {
                background: #4a86e8;
                border: 1px solid #4a86e8;
                width: 14px;
                height: 14px;
                margin: -5px 0;
                border-radius: 7px;
            }
            QCheckBox::indicator {
                width: 14px;
                height: 14px;
            }
            QComboBox {
                background-color: #555;
                border: 1px solid #666;
                padding: 5px;
                border-radius: 4px;
            }
            
            /* Dark dropdown list for combo box items */
            QComboBox QAbstractItemView {
                background-color: #555;          /* match combo box background */
                color: #f0f0f0;                 /* readable text color */
                selection-background-color: #4a86e8;  /* highlight selected item */
            }
            QTabWidget::pane {
                border-top: 2px solid #4a86e8;
            }
            QTabBar::tab {
                background: #3c3c3c;
                border: 1px solid #555;
                padding: 10px;
                border-top-left-radius: 6px;
                border-top-right-radius: 6px;
            }
            QTabBar::tab:selected {
                background: #4a86e8;
                color: white;
            }
        """
