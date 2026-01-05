from PyQt6.QtWidgets import QDialog, QVBoxLayout, QLabel, QLineEdit, QPushButton, QDialogButtonBox

class CalibrationDialog(QDialog):
    """A dialog to get calibration input from the user."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Calibration")
        self.init_ui()

    def init_ui(self):
        """Initializes the UI components of the calibration dialog."""
        layout = QVBoxLayout(self)
        
        layout.addWidget(QLabel("Enter the diameter of a known object (e.g., a 3mm ring) in millimeters:"))
        
        self.diameter_input = QLineEdit()
        self.diameter_input.setPlaceholderText("e.g., 3.0")
        layout.addWidget(self.diameter_input)
        
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def get_diameter(self):
        """Returns the diameter entered by the user."""
        try:
            return float(self.diameter_input.text())
        except ValueError:
            return None