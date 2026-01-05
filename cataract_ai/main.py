import sys
from PyQt6.QtWidgets import QApplication
from ui.main_window import CataractSegmentationApp

def main():
    """Main function to run the application."""
    app = QApplication(sys.argv)
    window = CataractSegmentationApp()
    window.show()
    sys.exit(app.exec())

if __name__ == '__main__':
    main()