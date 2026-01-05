from collections import deque
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QPainter, QColor, QPen
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QComboBox, QSpinBox
from PyQt6.QtCharts import QChart, QChartView, QLineSeries, QValueAxis, QScatterSeries

class MetricsChart(QWidget):
    """An enhanced chart widget for displaying real-time metrics with controls."""
    def __init__(self):
        super().__init__()
        self.setup_ui()
        self.setup_chart()
        
        self.data_points = deque(maxlen=100)
        self.frame_num = 0
        self.is_paused = False
        self.show_markers = False
        self.auto_scale = True
        
        # Statistics tracking
        self.min_value = float('inf')
        self.max_value = float('-inf')
        self.avg_value = 0
        
    def setup_ui(self):
        """Setup the main UI layout with controls."""
        layout = QVBoxLayout()
        
        # Chart view
        self.chart_view = QChartView()
        self.chart_view.setRenderHint(QPainter.RenderHint.Antialiasing)
        # self.chart_view.setMinimumHeight(400)
        layout.addWidget(self.chart_view)
        
        # Control panel
        controls = QHBoxLayout()
        
        # Pause/Resume button
        self.pause_btn = QPushButton("Pause")
        self.pause_btn.clicked.connect(self.toggle_pause)
        controls.addWidget(self.pause_btn)
        
        # Clear button
        clear_btn = QPushButton("Clear")
        clear_btn.clicked.connect(self.clear_data)
        controls.addWidget(clear_btn)
        
        # Export button
        export_btn = QPushButton("Export Data")
        export_btn.clicked.connect(self.export_data)
        controls.addWidget(export_btn)
        
        # Markers toggle
        markers_btn = QPushButton("Toggle Markers")
        markers_btn.clicked.connect(self.toggle_markers)
        controls.addWidget(markers_btn)
        
        # Auto-scale toggle
        autoscale_btn = QPushButton("Auto Scale: ON")
        autoscale_btn.setCheckable(True)
        autoscale_btn.setChecked(True)
        autoscale_btn.clicked.connect(lambda: self.toggle_auto_scale(autoscale_btn))
        controls.addWidget(autoscale_btn)
        
        # Window size control
        controls.addWidget(QLabel("Window:"))
        self.window_spin = QSpinBox()
        self.window_spin.setRange(10, 1000)
        self.window_spin.setValue(100)
        self.window_spin.setSuffix(" pts")
        self.window_spin.valueChanged.connect(self.update_window_size)
        controls.addWidget(self.window_spin)
        
        # Theme selector
        controls.addWidget(QLabel("Theme:"))
        self.theme_combo = QComboBox()
        self.theme_combo.addItems(["Dark", "Light", "Blue Cerulean", "Brown Sand", "Blue NCS", "High Contrast"])
        self.theme_combo.currentTextChanged.connect(self.change_theme)
        controls.addWidget(self.theme_combo)
        
        controls.addStretch()
        layout.addLayout(controls)
        
        # Statistics panel
        stats_layout = QHBoxLayout()
        self.min_label = QLabel("Min: --")
        self.max_label = QLabel("Max: --")
        self.avg_label = QLabel("Avg: --")
        self.current_label = QLabel("Current: --")
        
        stats_layout.addWidget(self.current_label)
        stats_layout.addWidget(self.min_label)
        stats_layout.addWidget(self.max_label)
        stats_layout.addWidget(self.avg_label)
        stats_layout.addStretch()
        
        layout.addLayout(stats_layout)
        self.setLayout(layout)
        
    def setup_chart(self):
        """Setup the chart and series."""
        self.chart = QChart()
        self.chart.setTheme(QChart.ChartTheme.ChartThemeDark)
        self.chart.setTitle("Pupil Size Over Time")
        self.chart.setAnimationOptions(QChart.AnimationOption.NoAnimation)
        
        # Main line series
        self.series = QLineSeries()
        self.series.setColor(QColor(74, 134, 232))
        pen = QPen(QColor(74, 134, 232))
        pen.setWidth(2)
        self.series.setPen(pen)
        self.chart.addSeries(self.series)
        
        # Scatter series for markers
        self.marker_series = QScatterSeries()
        self.marker_series.setColor(QColor(255, 87, 34))
        self.marker_series.setMarkerSize(8)
        self.marker_series.setVisible(False)
        self.chart.addSeries(self.marker_series)
        
        # Axes
        self.axis_x = QValueAxis()
        self.axis_x.setTitleText("Frame")
        self.axis_x.setRange(0, 100)
        self.axis_x.setLabelFormat("%d")
        
        self.axis_y = QValueAxis()
        self.axis_y.setTitleText("Pupil Radius (px)")
        self.axis_y.setRange(0, 200)
        self.axis_y.setLabelFormat("%.1f")
        
        self.chart.addAxis(self.axis_x, Qt.AlignmentFlag.AlignBottom)
        self.chart.addAxis(self.axis_y, Qt.AlignmentFlag.AlignLeft)
        self.series.attachAxis(self.axis_x)
        self.series.attachAxis(self.axis_y)
        self.marker_series.attachAxis(self.axis_x)
        self.marker_series.attachAxis(self.axis_y)
        
        self.chart_view.setChart(self.chart)
        
    def add_data_point(self, value):
        """Adds a new data point to the chart."""
        if self.is_paused:
            return
            
        self.frame_num += 1
        self.data_points.append((self.frame_num, value))
        
        # Update statistics
        self.update_statistics(value)
        
        # Update series
        self.series.clear()
        self.marker_series.clear()
        
        for x, y in self.data_points:
            self.series.append(x, y)
            if self.show_markers:
                self.marker_series.append(x, y)
        
        # Update axes
        if len(self.data_points) > 0:
            min_x = self.data_points[0][0]
            max_x = self.data_points[-1][0]
            self.axis_x.setRange(min_x, max_x)
            
            if self.auto_scale:
                values = [y for _, y in self.data_points]
                if values:
                    margin = (max(values) - min(values)) * 0.1 or 10
                    self.axis_y.setRange(
                        max(0, min(values) - margin),
                        max(values) + margin
                    )
    
    def update_statistics(self, value):
        """Update statistics labels."""
        self.min_value = min(self.min_value, value)
        self.max_value = max(self.max_value, value)
        
        if len(self.data_points) > 0:
            self.avg_value = sum(y for _, y in self.data_points) / len(self.data_points)
        
        self.current_label.setText(f"Current: {value:.1f}")
        self.min_label.setText(f"Min: {self.min_value:.1f}")
        self.max_label.setText(f"Max: {self.max_value:.1f}")
        self.avg_label.setText(f"Avg: {self.avg_value:.1f}")
    
    def toggle_pause(self):
        """Toggle pause/resume of data collection."""
        self.is_paused = not self.is_paused
        self.pause_btn.setText("Resume" if self.is_paused else "Pause")
    
    def clear_data(self):
        """Clear all data points."""
        self.data_points.clear()
        self.series.clear()
        self.marker_series.clear()
        self.frame_num = 0
        self.min_value = float('inf')
        self.max_value = float('-inf')
        self.avg_value = 0
        self.current_label.setText("Current: --")
        self.min_label.setText("Min: --")
        self.max_label.setText("Max: --")
        self.avg_label.setText("Avg: --")
    
    def toggle_markers(self):
        """Toggle data point markers."""
        self.show_markers = not self.show_markers
        self.marker_series.setVisible(self.show_markers)
    
    def toggle_auto_scale(self, button):
        """Toggle auto-scaling of Y axis."""
        self.auto_scale = button.isChecked()
        button.setText(f"Auto Scale: {'ON' if self.auto_scale else 'OFF'}")
    
    def update_window_size(self, size):
        """Update the data window size."""
        self.data_points = deque(list(self.data_points), maxlen=size)
    
    def change_theme(self, theme_name):
        """Change the chart theme."""
        themes = {
            "Dark": QChart.ChartTheme.ChartThemeDark,
            "Light": QChart.ChartTheme.ChartThemeLight,
            "Blue Cerulean": QChart.ChartTheme.ChartThemeBlueCerulean,
            "Brown Sand": QChart.ChartTheme.ChartThemeBrownSand,
            "Blue NCS": QChart.ChartTheme.ChartThemeBlueNcs,
            "High Contrast": QChart.ChartTheme.ChartThemeHighContrast
        }
        self.chart.setTheme(themes.get(theme_name, QChart.ChartTheme.ChartThemeDark))
    
    def export_data(self):
        """Export data to console (can be extended to save to file)."""
        print("\n=== Exported Data ===")
        print("Frame, Value")
        for x, y in self.data_points:
            print(f"{x}, {y}")
        print(f"\nStatistics:")
        print(f"Min: {self.min_value:.2f}")
        print(f"Max: {self.max_value:.2f}")
        print(f"Avg: {self.avg_value:.2f}")
        print("=" * 20)
        
    def set_title(self, title):
        """Set the chart title."""
        self.chart.setTitle(title)
    
    def set_y_axis_label(self, label):
        """Set the Y axis label."""
        self.axis_y.setTitleText(label)