from PyQt6.QtWidgets import QGroupBox, QGridLayout, QLabel

class StatsPanel(QGroupBox):
    """A widget to display real-time statistics."""
    def __init__(self):
        super().__init__("📊 Real-time Analytics")
        self.init_ui()
        
    def init_ui(self):
        """Initializes the UI components of the stats panel."""
        layout = QGridLayout()
        self.setLayout(layout)
        
        self.stats = {
            'fps': QLabel("FPS: --"),
            'pupil_size': QLabel("Pupil Ø: --"),
            'confidence': QLabel("Confidence: --"),
            'instruments': QLabel("Instruments: --"),
            'frame_count': QLabel("Frames: 0"),
            'processing_time': QLabel("Process: -- ms"),
            'surgical_phase': QLabel("Phase: START"),
            'path_length': QLabel("Path Length: 0.00 px"),
            'motion_smoothness': QLabel("Smoothness: 0.00"),
        }
        
        row = 0
        for key, label in self.stats.items():
            label.setStyleSheet("color: #00ff88; font-weight: bold; font-size: 11px;")
            layout.addWidget(label, row, 0)
            row += 1
            
        self.setStyleSheet("""
            QGroupBox {
                color: white;
                border: 2px solid #4a86e8;
                border-radius: 8px;
                margin-top: 10px;
                font-weight: bold;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
        """)
    
    def update_stats(self, stats_dict):
        """Updates the statistics labels with new values."""
        for key, value in stats_dict.items():
            if key in self.stats:
                self.stats[key].setText(value)