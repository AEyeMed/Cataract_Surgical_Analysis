import sys
import csv
import cv2
import numpy as np
from collections import deque
from PyQt6.QtWidgets import (
    QMainWindow, QLabel, QPushButton,
    QVBoxLayout, QWidget, QFileDialog, QProgressBar,
    QCheckBox, QHBoxLayout, QSlider, QSpinBox, QGroupBox,
    QGridLayout, QComboBox, QSplitter, QFrame, QTabWidget,
    QListWidget, QStackedWidget, QScrollArea
)
from PyQt6.QtCore import Qt, QTimer, QRectF, QPointF, pyqtSignal, QMimeData
from PyQt6.QtGui import (
    QImage, QPixmap, QPainter, QColor, QPen, QBrush,
    QPainterPath, QFont, QDragEnterEvent, QDropEvent, QLinearGradient, QKeySequence
)
from ultralytics import YOLO

from .video_display import VideoDisplayWidget
from .stats_panel import StatsPanel
from .metrics_chart import MetricsChart
from .scene_graph_chart import SceneGraphVisualization
from .log_viewer import LogViewer
from .calibration_dialog import CalibrationDialog
from core.inference import mock_yolo_inference
from utils.logger import logger
from ui.styles import DARK_THEME,DARK_THEME2
from ui.widgets.log_panel import LogPanel
from core.instrument_tracker import InstrumentTracker, find_instrument_tip
# from core.event_detector import EventDetector
from core.safety_monitor import SafetyMonitor
from core.skill_assessor import SkillAssessor
from core.heatmap_generator import HeatmapGenerator
from core.overlay_render import OverlayRenderer


class CataractSegmentationApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("🔬 Advanced Cataract Surgery Analysis System")
        self.resize(1600, 1000)
        self.setAcceptDrops(True)

        # Model
        self.models_path = {'incision': '/home/zack/Desktop/workspace/zhaoubuntu/Segmentation/Yolo/runs/segment/train11/weights/best.pt',
                            'tools': '/home/zack/Desktop/workspace/zhaoubuntu/Segmentation/Yolo/runs/segment/train9/weights/best.pt',
                            'phase': '/home/zack/Desktop/workspace/zhaoubuntu/Segmentation/Yolo/runs/classify/train3/weights/best.pt'}
        # self.model_path = '/home/zack/Desktop/workspace/zhaoubuntu/Segmentation/Yolo/runs/segment/train11/weights/best.pt'
        
        # Video state
        self.cap = None
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_frame)
        self.fps = 0
        self.frame_count = 0
        self.total_frames = 0
        self.last_time = cv2.getTickCount()
        self.processing_times = deque(maxlen=30)
        
        # Visualization settings
        self.visualization_mode = "Standard"
        self.mask_opacity = 50
        self.show_heatmap = False
        self.record_mode = False
        self.comparison_mode = True
        
        # Analytics
        self.pupil_sizes = []
        self.instrument_positions = []
        self.instrument_tracker = InstrumentTracker()
        # self.event_detector = EventDetector()
        self.current_phase = None
        self.safety_monitor = None
        self.skill_assessor = SkillAssessor()
        self.heatmap_generator = None
        self.px_to_mm_ratio = None

        # Visualization
        self.overlay_renderer = OverlayRenderer()
        # UI
        self.init_ui()

    def init_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setSpacing(10)
        main_layout.setContentsMargins(15, 15, 15, 15)
        self.setup_shortcuts()

        # Header
        header = self.create_header()
        main_layout.addWidget(header)

        # Main content area with splitter
        content_splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # Left panel (video displays)
        video_panel = self.create_video_panel()
        content_splitter.addWidget(video_panel)
        
        # Right panel (controls and analytics)
        control_panel = self.create_control_panel()
        content_splitter.addWidget(control_panel)
        
        content_splitter.setSizes([1000, 600])
        main_layout.addWidget(content_splitter)

        # Bottom status bar
        status_bar = self.create_status_bar()
        main_layout.addWidget(status_bar)

        # Apply dark theme
        self.setStyleSheet(DARK_THEME)
        # self.apply_theme()
        
        # Load model

        self.models = {}
        logger.info("Loading YOLO model...")
        for model_name, model_path in self.models_path.items():
            try:
                self.models[model_name] = YOLO(model_path)
                self.status_label.setText(f"✅ Model {model_name} loaded successfully")
                logger.info(f"Model {model_name} loaded successfully.")
                self.log_panel.log(f"Model {model_name} loaded successfully.", "SUCCESS")
            except Exception as e:
                self.status_label.setText(f"❌ Error loading model {model_name}: {e}")
                logger.error(f"Error loading model {model_name}: {e}", exc_info=True)
                self.log_panel.log(f"Error loading model {model_name}: {e}", "ERROR")
                self.models[model_name] = None



    def create_header(self):
        header = QFrame()
        header.setStyleSheet("""
            QFrame {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #1a237e, stop:1 #4a148c);
                border-radius: 10px;
                padding: 5px;
            }
        """)
        layout = QHBoxLayout(header)
        
        title = QLabel("🔬 Advanced Cataract Surgery Analysis System")
        title.setFont(QFont("Arial", 18, QFont.Weight.Bold))
        title.setStyleSheet("color: white;")
        layout.addWidget(title)
        
        layout.addStretch()
        
        version = QLabel("v2.0 • AI-Powered")
        version.setStyleSheet("color: #b0bec5; font-size: 11px;")
        layout.addWidget(version)
        
        return header

    def create_video_panel(self):
        panel = QWidget()
        layout = QVBoxLayout(panel)
        
        # Video displays
        video_splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # Original video
        self.original_video = VideoDisplayWidget("Original Video")
        video_splitter.addWidget(self.original_video)
        
        # Processed video
        self.processed_video = VideoDisplayWidget("Processed Video")
        video_splitter.addWidget(self.processed_video)
        
        layout.addWidget(video_splitter)
        
        # Playback controls
        playback = self.create_playback_controls()
        layout.addWidget(playback)
        
        return panel

    def create_playback_controls(self):
        group = QGroupBox("⏯️ Playback Controls")
        layout = QHBoxLayout()
        group.setLayout(layout)
        
        self.play_pause_btn = QPushButton("▶️ Play")
        self.play_pause_btn.clicked.connect(self.toggle_playback)
        self.play_pause_btn.setEnabled(False)
        layout.addWidget(self.play_pause_btn)
        
        self.stop_btn = QPushButton("⏹️ Stop")
        self.stop_btn.clicked.connect(self.stop_video)
        self.stop_btn.setEnabled(False)
        layout.addWidget(self.stop_btn)
        
        layout.addWidget(QLabel("Speed:"))
        self.speed_slider = QSlider(Qt.Orientation.Horizontal)
        self.speed_slider.setRange(10, 200)
        self.speed_slider.setValue(100)
        self.speed_slider.setTickPosition(QSlider.TickPosition.TicksBelow)
        self.speed_slider.setTickInterval(50)
        self.speed_slider.valueChanged.connect(self.change_speed)
        layout.addWidget(self.speed_slider)
        
        self.speed_label = QLabel("1.0x")
        layout.addWidget(self.speed_label)
        
        # Progress slider
        layout.addWidget(QLabel("Position:"))
        self.progress_slider = QSlider(Qt.Orientation.Horizontal)
        self.progress_slider.setEnabled(False)
        self.progress_slider.valueChanged.connect(self.seek_video)
        layout.addWidget(self.progress_slider)
        
        return group

    def create_control_panel(self):
        panel = QWidget()
        layout = QVBoxLayout(panel)
        
        # Tabs for different control sections
        tabs = QTabWidget()
        
        # File operations tab
        file_tab = self.create_file_tab()
        tabs.addTab(file_tab, "📁 File")
        
        # Visualization tab
        viz_tab = self.create_visualization_tab()
        tabs.addTab(viz_tab, "🎨 Visualization")
        
        # Analytics tab
        analytics_tab = self.create_analytics_tab()
        tabs.addTab(analytics_tab, "📊 Analytics")

        # Log viewer tab
        # log_tab = LogViewer() ### new log penal
        # tabs.addTab(log_tab, "📜 Logs")
        logs_tab = self.create_logs_tab()
        tabs.addTab(logs_tab, "📋 Logs")
        
        layout.addWidget(tabs)
        
        return panel

    def create_file_tab(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        self.upload_btn = QPushButton("📁 Load Video File")
        self.upload_btn.clicked.connect(self.load_video)
        self.upload_btn.setStyleSheet("""
            QPushButton {
                font-size: 14px;
                padding: 12px;
                background-color: #4a86e8;
                border-radius: 6px;
            }
            QPushButton:hover {
                background-color: #3a76d8;
            }
        """)
        layout.addWidget(self.upload_btn)
        
        self.snapshot_btn = QPushButton("📸 Capture Snapshot")
        self.snapshot_btn.clicked.connect(self.capture_snapshot)
        self.snapshot_btn.setEnabled(False)
        layout.addWidget(self.snapshot_btn)
        
        self.record_btn = QPushButton("🔴 Start Recording")
        self.record_btn.clicked.connect(self.toggle_recording)
        self.record_btn.setEnabled(False)
        layout.addWidget(self.record_btn)
        
        self.export_btn = QPushButton("💾 Export Analysis Data")
        self.export_btn.clicked.connect(self.export_data)
        self.export_btn.setEnabled(False)
        layout.addWidget(self.export_btn)

        self.calibrate_btn = QPushButton("📏 Calibrate")
        self.calibrate_btn.clicked.connect(self.open_calibration_dialog)
        layout.addWidget(self.calibrate_btn)
        
        layout.addStretch()
        return widget

    def create_visualization_tab(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Visualization mode
        mode_group = QGroupBox("Visualization Mode")
        mode_layout = QVBoxLayout()
        self.viz_combo = QComboBox()
        self.viz_combo.addItems([
            "Standard",
            "High Contrast",
            "Heatmap",
            "Edge Detection",
            "Clinical View"
        ])
        self.viz_combo.currentTextChanged.connect(self.change_viz_mode)
        mode_layout.addWidget(self.viz_combo)
        mode_group.setLayout(mode_layout)
        layout.addWidget(mode_group)
        
        # Overlay controls
        overlay_group = QGroupBox("Overlay Options")
        overlay_layout = QVBoxLayout()
        
        self.overlay_mask_cb = QCheckBox("Show Segmentation Masks")
        self.overlay_mask_cb.setChecked(True)
        self.overlay_mask_cb.toggled.connect(self.update_overlay_settings)
        overlay_layout.addWidget(self.overlay_mask_cb)
        
        self.overlay_trajectory_cb = QCheckBox("Show Trajectory")
        self.overlay_trajectory_cb.setChecked(True)
        self.overlay_trajectory_cb.toggled.connect(self.update_overlay_settings)
        overlay_layout.addWidget(self.overlay_trajectory_cb)

        
        self.overlay_tri_cb = QCheckBox("Show Incision Triangles")
        self.overlay_tri_cb.setChecked(True)
        self.overlay_tri_cb.toggled.connect(self.update_overlay_settings)
        overlay_layout.addWidget(self.overlay_tri_cb)
        
        self.overlay_clock_cb = QCheckBox("Show Clock Face")
        self.overlay_clock_cb.setChecked(True)
        self.overlay_clock_cb.toggled.connect(self.update_overlay_settings)
        overlay_layout.addWidget(self.overlay_clock_cb)
        
        self.overlay_grid_cb = QCheckBox("Show Reference Grid")
        self.overlay_grid_cb.setChecked(False)
        self.overlay_grid_cb.toggled.connect(self.update_overlay_settings)
        overlay_layout.addWidget(self.overlay_grid_cb)
        
        self.overlay_measurements_cb = QCheckBox("Show Measurements")
        self.overlay_measurements_cb.setChecked(True)
        self.overlay_measurements_cb.toggled.connect(self.update_overlay_settings)
        overlay_layout.addWidget(self.overlay_measurements_cb)

        self.view_3d_cb = QCheckBox("Enable 3D Pupil View")
        self.view_3d_cb.toggled.connect(self.toggle_3d_view)
        overlay_layout.addWidget(self.view_3d_cb)

        self.show_heatmap_cb = QCheckBox("Show Dwell Time Heatmap")
        self.show_heatmap_cb.toggled.connect(self.toggle_heatmap)
        overlay_layout.addWidget(self.show_heatmap_cb)
        
        overlay_group.setLayout(overlay_layout)
        layout.addWidget(overlay_group)
        
        # Mask opacity
        opacity_group = QGroupBox("Mask Opacity")
        opacity_layout = QVBoxLayout()
        self.opacity_slider = QSlider(Qt.Orientation.Horizontal)
        self.opacity_slider.setRange(0, 100)
        self.opacity_slider.setValue(50)
        self.opacity_slider.valueChanged.connect(self.update_opacity)
        opacity_layout.addWidget(self.opacity_slider)
        self.opacity_label = QLabel("50%")
        opacity_layout.addWidget(self.opacity_label)
        opacity_group.setLayout(opacity_layout)
        layout.addWidget(opacity_group)
        
        # Comparison mode
        self.comparison_cb = QCheckBox("Side-by-Side Comparison")
        self.comparison_cb.setChecked(True)
        layout.addWidget(self.comparison_cb)
        
        layout.addStretch()
        return widget

    def create_analytics_tab(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Statistics panel
        self.stats_panel = StatsPanel()
        layout.addWidget(self.stats_panel)
        
        # Dynamic chart area with stacked widget
        self.chart_stack = QStackedWidget()
        
        # Create different chart/visualization widgets
        self.pupil_chart = MetricsChart()
        self.distance_chart = MetricsChart()  # Or different visualization widget
        self.test_chart = MetricsChart()
        # self.instrument_tracker = QWidget()  # Placeholder for instrument tracking visualization
        # self.motion_analysis = QWidget()  # Placeholder for motion analysis visualization
        self.motion_analysis = SceneGraphVisualization()  # Replace the placeholder
        # scroll = QScrollArea()
        # scroll.setWidget(self.motion_analysis)
        # scroll.setWidgetResizable(True)  # 🔑 Key line
        
        # Add all visualizations to the stack
        self.chart_stack.addWidget(self.pupil_chart)  # Index 0
        self.chart_stack.addWidget(self.distance_chart)  # Index 1
        # self.chart_stack.addWidget(self.instrument_tracker)  # Index 2
        self.chart_stack.addWidget(self.motion_analysis)  # Index 2
        self.chart_stack.addWidget(self.test_chart)  # Index 3
        
        layout.addWidget(self.chart_stack)
        
        # Analysis controls with buttons to switch views
        analysis_group = QGroupBox("Analysis Tools")
        analysis_layout = QGridLayout()

        # Create buttons
        self.pupil_chart_btn = QPushButton("👁️ Pupil Metrics")
        self.measure_distance_btn = QPushButton("📏 Measure Distance")
        self.analyze_motion_btn = QPushButton("📈 Analyze Motion")
        self.test_chart_btn = QPushButton("📈 Test Chart")

        # Optional: add more later if needed
        buttons = [
            self.pupil_chart_btn,
            self.measure_distance_btn,
            self.analyze_motion_btn,
            self.test_chart_btn,
            # Add up to 3 more for full 2x3 grid
        ]

        # Configure buttons
        for idx, btn in enumerate(buttons):
            btn.setCheckable(True)
            btn.clicked.connect(lambda checked, i=idx: self.switch_chart_view(i))

        self.pupil_chart_btn.setChecked(True)  # Default selected

        # Layout in 2 rows × 3 columns
        analysis_layout = QGridLayout()
        row, col = 0, 0
        for btn in buttons:
            analysis_layout.addWidget(btn, row, col)
            col += 1
            if col == 3:
                col = 0
                row += 1

        analysis_group = QGroupBox("Analysis Tools")
        analysis_group.setLayout(analysis_layout)
        layout.addWidget(analysis_group)
                
        # Store buttons for exclusive selection
        self.chart_view_buttons = [
            self.pupil_chart_btn,
            self.measure_distance_btn,
            # self.track_instrument_btn,
            self.analyze_motion_btn,
            self.test_chart_btn
        ]
        
        layout.addStretch()
        return widget

    def switch_chart_view(self, index):
        """Switch between different chart views"""
        # Update stacked widget
        self.chart_stack.setCurrentIndex(index)
        
        # Update button states (exclusive selection)
        for i, btn in enumerate(self.chart_view_buttons):
            btn.setChecked(i == index)
    
    def create_logs_tab(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        self.log_panel = LogPanel()
        layout.addWidget(self.log_panel)
        
        button_layout = QHBoxLayout()
        
        clear_btn = QPushButton("🗑️ Clear Logs")
        clear_btn.clicked.connect(self.log_panel.log_text.clear)
        button_layout.addWidget(clear_btn)
        
        export_logs_btn = QPushButton("💾 Export Logs")
        export_logs_btn.clicked.connect(self.export_logs)
        button_layout.addWidget(export_logs_btn)
        
        button_layout.addStretch()
        layout.addLayout(button_layout)
        
        layout.addStretch()
        return widget

    def create_status_bar(self):
        bar = QFrame()
        bar.setStyleSheet("background-color: #2a2a2a; border-top: 1px solid #444;")
        layout = QHBoxLayout(bar)
        
        self.status_label = QLabel("Welcome! Load a video to begin analysis.")
        self.status_label.setStyleSheet("color: #ccc;")
        layout.addWidget(self.status_label)
        
        layout.addStretch()
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setMaximumWidth(200)
        self.progress_bar.setTextVisible(False)
        layout.addWidget(self.progress_bar)
        
        return bar

    # def apply_theme(self):
    #     self.setStyleSheet("""
    #         QMainWindow {
    #             background-color: #2d2d2d;
    #         }
    #         QWidget {
    #             color: #f0f0f0;
    #             font-size: 11px;
    #         }
    #         QGroupBox {
    #             background-color: #3c3c3c;
    #             border: 1px solid #555;
    #             border-radius: 6px;
    #             margin-top: 10px;
    #             font-weight: bold;
    #         }
    #         QGroupBox::title {
    #             subcontrol-origin: margin;
    #             left: 10px;
    #             padding: 0 5px;
    #         }
    #         QPushButton {
    #             background-color: #555;
    #             border: 1px solid #666;
    #             padding: 8px;
    #             border-radius: 4px;
    #         }
    #         QPushButton:hover {
    #             background-color: #666;
    #         }
    #         QPushButton:pressed {
    #             background-color: #444;
    #         }
    #         QPushButton:disabled {
    #             background-color: #444;
    #             color: #888;
    #         }
    #         QSlider::groove:horizontal {
    #             border: 1px solid #444;
    #             height: 4px;
    #             background: #333;
    #             margin: 2px 0;
    #             border-radius: 2px;
    #         }
    #         QSlider::handle:horizontal {
    #             background: #4a86e8;
    #             border: 1px solid #4a86e8;
    #             width: 14px;
    #             height: 14px;
    #             margin: -5px 0;
    #             border-radius: 7px;
    #         }
    #         QCheckBox::indicator {
    #             width: 14px;
    #             height: 14px;
    #         }
    #         QComboBox {
    #             background-color: #555;
    #             border: 1px solid #666;
    #             padding: 5px;
    #             border-radius: 4px;
    #         }
            
    #         /* Dark dropdown list for combo box items */
    #         QComboBox QAbstractItemView {
    #             background-color: #555;          /* match combo box background */
    #             color: #f0f0f0;                 /* readable text color */
    #             selection-background-color: #4a86e8;  /* highlight selected item */
    #         }
    #         QTabWidget::pane {
    #             border-top: 2px solid #4a86e8;
    #         }
    #         QTabBar::tab {
    #             background: #3c3c3c;
    #             border: 1px solid #555;
    #             padding: 10px;
    #             border-top-left-radius: 6px;
    #             border-top-right-radius: 6px;
    #         }
    #         QTabBar::tab:selected {
    #             background: #4a86e8;
    #             color: white;
    #         }
    #     """)

    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent):
        urls = event.mimeData().urls()
        if urls:
            filepath = urls[0].toLocalFile()
            if filepath.lower().endswith(('.mp4', '.avi', '.mov', '.mkv')):
                self.load_video(filepath)

    def load_video(self, filepath=None):
        if not filepath:
            filepath, _ = QFileDialog.getOpenFileName(
                self, "Open Video", "", "Video Files (*.mp4 *.avi *.mov *.mkv)"
            )
        if not filepath:
            return

        self.cap = cv2.VideoCapture(filepath)
        if not self.cap.isOpened():
            self.status_label.setText(f"❌ Error: Could not open video file: {filepath}")
            logger.error(f"Could not open video file: {filepath}")
            self.log_panel.log(f"Could not open video file: {filepath}", "ERROR")
            return

        self.total_frames = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
        self.fps = self.cap.get(cv2.CAP_PROP_FPS)
        self.frame_count = 0
        self.progress_slider.setRange(0, self.total_frames)
        self.progress_slider.setEnabled(True)
        self.play_pause_btn.setEnabled(True)
        self.stop_btn.setEnabled(True)
        self.snapshot_btn.setEnabled(True)
        self.record_btn.setEnabled(True)
        self.export_btn.setEnabled(True)
        
        self.status_label.setText(f"▶️ Video loaded: {filepath}")
        logger.info(f"Video loaded: {filepath}")
        self.log_panel.log(f"Video loaded: {filepath}", "INFO")
        self.timer.start(int(1000 / self.fps))
        self.play_pause_btn.setText("⏸️ Pause")

    def update_frame(self):
        if self.cap is None or not self.cap.isOpened():
            return

        start_time = cv2.getTickCount()
        
        ret, frame = self.cap.read()
        if not ret:
            self.stop_video()
            self.status_label.setText("⏹️ Video ended")
            self.play_pause_btn.setText("▶️ Play")
            self.log_panel.log("Video playback completed", "INFO")
            return
        if self.comparison_mode:
            rgb_orig = cv2.cvtColor(frame.copy(), cv2.COLOR_BGR2RGB)
            h, w, ch = rgb_orig.shape
            qt_orig = QImage(rgb_orig.data, w, h, ch * w, QImage.Format.Format_RGB888)
            self.original_video.setPixmap(QPixmap.fromImage(qt_orig).scaled(
                self.original_video.size(), Qt.AspectRatioMode.KeepAspectRatio, 
                Qt.TransformationMode.SmoothTransformation
            ))

        # if self.heatmap_generator is None:
        #     h, w, _ = frame.shape
        #     self.heatmap_generator = HeatmapGenerator(w, h)

        # masks = run_inference(frame, self.model)
        # processed_frame = self.overlay_renderer.render(frame.copy(), masks)
        # processed_frame = apply_visualization_mode(processed_frame, self.visualization_mode)

        # rgb_proc = cv2.cvtColor(processed_frame, cv2.COLOR_BGR2RGB)
        # h, w, ch = rgb_proc.shape
        # qt_proc = QImage(rgb_proc.data, w, h, ch * w, QImage.Format.Format_RGB888)
        # self.processed_video.setPixmap(QPixmap.fromImage(qt_proc).scaled(
        #     self.processed_video.size(), Qt.AspectRatioMode.KeepAspectRatio, 
        #     Qt.TransformationMode.SmoothTransformation
        # ))
        
        self.frame_count += 1
        # Update slider without triggering its valueChanged signal to avoid recursion
        self.progress_slider.blockSignals(True)
        self.progress_slider.setValue(self.frame_count)
        self.progress_slider.blockSignals(False)

        # --- Inference ---
        try:
            if self.models:
                results = mock_yolo_inference(frame, self.models)
                
                # processed_frame = self.draw_overlays(frame.copy(), results)
                processed_frame = self.overlay_renderer.render(frame.copy(), results)
                self.update_analytics(results)
            else:
                processed_frame = frame.copy()
                self.processed_video.info_text = "Model not loaded. Displaying raw video."
        except Exception as e:
            logger.error(f"Error during inference or overlay: {e}", exc_info=True)
            self.log_panel.log(f"Error during inference or overlay: {e}", "ERROR")
            processed_frame = frame.copy() # Fallback to original frame
            self.processed_video.info_text = f"Error: {e}"

        # --- Display ---
        self.display_image(self.original_video, frame)
        self.display_image(self.processed_video, processed_frame)

        # --- Performance ---
        end_time = cv2.getTickCount()
        processing_time = (end_time - start_time) / cv2.getTickFrequency() * 1000
        self.processing_times.append(processing_time)
        
        current_time = cv2.getTickCount()
        fps = cv2.getTickFrequency() / (current_time - self.last_time)
        self.last_time = current_time
        
        self.update_stats_panel(fps, processing_time)

    # def draw_overlays(self, image, results):
    #     h, w, _ = image.shape
    #     opacity = self.mask_opacity / 100.0
    #     overlay = image.copy()

    #     # Draw pupil mask
    #     if 1 in results and self.overlay_mask_cb.isChecked():
    #         pupil_mask = results[1]
    #         colored_mask = np.zeros_like(image, dtype=np.uint8)
    #         colored_mask[pupil_mask == 1] = (74, 134, 232) # Blue
    #         cv2.addWeighted(overlay, 1, colored_mask, opacity, 0, image)

    #     # Draw instrument mask
    #     if 2 in results and self.overlay_mask_cb.isChecked():
    #         instrument_mask = results[2]
    #         colored_mask = np.zeros_like(image, dtype=np.uint8)
    #         colored_mask[instrument_mask == 1] = (255, 10, 10) # Red
    #         cv2.addWeighted(overlay, 1, colored_mask, opacity, 0, image)

    #     # Draw instrument tip
    #     if 'tip' in results:
    #         tip_pos = results['tip']
    #         tip_radius = results.get('tip_radius', 5)
    #         cv2.circle(image, tip_pos, int(tip_radius), (0, 255, 255), -1) # Yellow dot
    #         cv2.circle(image, tip_pos, int(tip_radius) + 5, (0, 255, 255), 1)

    #     # Add other overlays based on checkboxes
    #     if self.overlay_grid_cb.isChecked():
    #         self.draw_grid(image, w, h)
    #     if self.overlay_clock_cb.isChecked():
    #         self.draw_clock_face(image, w, h)
        
    #     self.draw_instrument_path(image, self.instrument_tracker)
        
    #     if self.safety_monitor:
    #         self.draw_safety_zones(image, self.safety_monitor)

    #     if self.show_heatmap:
    #         self.heatmap_generator.update(self.instrument_positions)
    #         heatmap = self.heatmap_generator.get_heatmap()
    #         cv2.addWeighted(image, 0.6, heatmap, 0.4, 0, image)

    #     return image

    def update_analytics(self, results):
        pupil_center = results.get('pupil_center')
        pupil_radius = results.get('pupil_radius')

        if pupil_radius is not None:
            self.pupil_sizes.append(pupil_radius)
            if self.px_to_mm_ratio:
                pupil_radius_mm = pupil_radius * self.px_to_mm_ratio
                self.pupil_chart.add_data_point(pupil_radius_mm)
                self.pupil_chart.axis_y.setTitleText("Pupil Radius (mm)")
            else:
                self.pupil_chart.add_data_point(pupil_radius)
                self.pupil_chart.axis_y.setTitleText("Pupil Radius (px)")

        self.motion_analysis.create_cataract_graph(results)
        
        tip = results.get('tip')
        timestamp = self.frame_count / self.fps if self.fps > 0 else 0
        self.instrument_tracker.update(tip, timestamp)
        if tip:
            self.instrument_positions.append(tip)
        
        self.skill_assessor.update(self.instrument_tracker)

        # Event detection & Safety monitoring
        if pupil_center and pupil_radius:
            if not self.safety_monitor:
                self.safety_monitor = SafetyMonitor(pupil_center, pupil_radius)
            
            self.current_phase = results.get('phase', 'IDLE')
            # events = self.event_detector.detect_events(
            #     self.instrument_tracker, pupil_center, pupil_radius, timestamp
            # )
            

            if tip:
                breaches = self.safety_monitor.check_instrument_position(tip, timestamp)
                if breaches:
                    self.processed_video.info_text = f"SAFETY ALERT: Breached {', '.join(breaches)}"
                    logger.warning(f"Safety breach detected: {breaches}")

    def update_stats_panel(self, fps, proc_time):
        pupil_size_text = "Pupil Ø: --"
        if self.pupil_sizes:
            last_pupil_size_px = self.pupil_sizes[-1]
            if self.px_to_mm_ratio:
                pupil_size_mm = last_pupil_size_px * self.px_to_mm_ratio
                pupil_size_text = f"Pupil Ø: {pupil_size_mm:.2f} mm"
            else:
                pupil_size_text = f"Pupil Ø: {last_pupil_size_px:.2f} px"

        stats = {
            'fps': f"FPS: {fps:.1f}",
            'pupil_size': pupil_size_text,
            'frame_count': f"Frames: {self.frame_count}/{self.total_frames}",
            'processing_time': f"Process: {np.mean(self.processing_times):.1f} ms",
            'instrument_speed': f"Speed: {self.instrument_tracker.speeds[-1]:.2f} px/s" if self.instrument_tracker.speeds else "Speed: N/A",
            'path_length': f"Path: {self.skill_assessor.metrics['path_length']:.2f} px",
            'surgical_phase': f"Phase: {self.current_phase}",
            'motion_smoothness': f"Smoothness: {self.skill_assessor.metrics['motion_smoothness']:.2f}",
        }
        self.stats_panel.update_stats(stats)

    def display_image(self, label, img):
        qformat = QImage.Format.Format_RGB888
        if len(img.shape) == 2: # Grayscale
            qformat = QImage.Format.Format_Grayscale8
        
        img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        h, w, ch = img.shape
        bytes_per_line = ch * w
        qimg = QImage(img.data, w, h, bytes_per_line, qformat)
        
        pixmap = QPixmap.fromImage(qimg)
        label.setPixmap(pixmap.scaled(
            label.video_label.size(), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
        ))

    def toggle_playback(self):
        if self.timer.isActive():
            self.timer.stop()
            self.play_pause_btn.setText("▶️ Play")
            self.status_label.setText("⏸️ Paused")
        else:
            self.timer.start(int(1000 / self.fps))
            self.play_pause_btn.setText("⏸️ Pause")
            self.status_label.setText("▶️ Playing")

    def stop_video(self):
        self.timer.stop()
        if self.cap:
            self.cap.release()
        self.cap = None
        self.play_pause_btn.setText("▶️ Play")
        self.play_pause_btn.setEnabled(False)
        self.stop_btn.setEnabled(False)
        self.progress_slider.setValue(0)
        self.progress_slider.setEnabled(False)
        self.snapshot_btn.setEnabled(False)
        self.record_btn.setEnabled(False)
        self.export_btn.setEnabled(False)
        self.status_label.setText("⏹️ Video stopped. Load a new video.")
        self.original_video.clear()
        self.processed_video.clear()

    def seek_video(self, frame_num):
        if self.cap:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, frame_num)
            self.frame_count = frame_num
            # Update slider without triggering its valueChanged signal to avoid recursion
            self.progress_slider.blockSignals(True)
            self.progress_slider.setValue(self.frame_count)
            self.progress_slider.blockSignals(False)
            # Refresh displayed frame after seeking
            self.update_frame()

    def change_speed(self, value):
        speed_multiplier = value / 100.0
        self.speed_label.setText(f"{speed_multiplier:.1f}x")
        if self.timer.isActive():
            self.timer.setInterval(int(1000 / (self.fps * speed_multiplier)))

    def change_viz_mode(self, mode):
        self.visualization_mode = mode
        self.status_label.setText(f"🎨 Visualization mode changed to: {mode}")

    def update_opacity(self, value):
        self.mask_opacity = value
        self.overlay_renderer.mask_opacity = value
        self.opacity_label.setText(f"{value}%")
    def update_overlay_settings(self):
        self.overlay_renderer.show_masks = self.overlay_mask_cb.isChecked()
        self.overlay_renderer.show_triangles = self.overlay_tri_cb.isChecked()
        self.overlay_renderer.show_clock = self.overlay_clock_cb.isChecked()
        self.overlay_renderer.show_grid = self.overlay_grid_cb.isChecked()
        self.overlay_renderer.show_trajectory = self.overlay_trajectory_cb.isChecked()
        self.overlay_renderer.show_measurements = self.overlay_measurements_cb.isChecked()

    def toggle_comparison(self):
        self.comparison_mode = self.comparison_cb.isChecked()

    def capture_snapshot(self):
        if self.processed_video.pixmap():
            filepath, _ = QFileDialog.getSaveFileName(
                self, "Save Snapshot", "snapshot.png", "Image Files (*.png *.jpg)"
            )
            if filepath:
                self.processed_video.pixmap().save(filepath)
                self.status_label.setText(f"📸 Snapshot saved to {filepath}")
                logger.info(f"Snapshot saved to {filepath}")
                self.log_panel.log(f"Snapshot saved to {filepath}", "INFO")

    def toggle_recording(self):
        # Placeholder for recording functionality
        self.record_mode = not self.record_mode
        if self.record_mode:
            self.record_btn.setText("■ Stop Recording")
            self.record_btn.setStyleSheet("background-color: #e53935;")
            self.status_label.setText("🔴 Recording started...")
        else:
            self.record_btn.setText("🔴 Start Recording")
            self.record_btn.setStyleSheet("")
            self.status_label.setText("⏹️ Recording stopped.")

    def export_data(self):
        filepath, _ = QFileDialog.getSaveFileName(
            self, "Export Data", "analysis_data.csv", "CSV Files (*.csv)"
        )
        if not filepath:
            return

        try:
            with open(filepath, 'w', newline='') as csvfile:
                writer = csv.writer(csvfile)
                
                # Header
                writer.writerow(["Timestamp", "Pupil Radius (px)", "Instrument X", "Instrument Y", "Surgical Phase", "Safety Breaches"])
                
                # Data
                num_frames = len(self.pupil_sizes)
                for i in range(num_frames):
                    timestamp = i / self.fps if self.fps > 0 else 0
                    pupil_radius = self.pupil_sizes[i]
                    inst_pos = self.instrument_positions[i] if i < len(self.instrument_positions) else ('', '')
                    phase = self.current_phase if self.current_phase else ''
                    breaches = [b for b in self.safety_monitor.breaches if abs(b['timestamp'] - timestamp) < 1/self.fps] if self.safety_monitor else []
                    
                    writer.writerow([timestamp, pupil_radius, inst_pos[0], inst_pos[1], phase, ", ".join([b['zone'] for b in breaches])])

            self.status_label.setText(f"💾 Analysis data exported to {filepath}")
            logger.info(f"Analysis data exported to {filepath}")
        except Exception as e:
            self.status_label.setText(f"❌ Error exporting data: {e}")
            logger.error(f"Error exporting data: {e}", exc_info=True)
    
    def export_logs(self):
        filename = f"system_logs.txt"
        self.log_panel.log(f"Logs exported to: {filename}", "SUCCESS")


    # --- Drawing Helpers ---
    def draw_instrument_path(self, image, tracker):
        """Draws the instrument's path on the image."""
        if len(tracker.trajectory) > 1:
            points = np.array(tracker.trajectory, dtype=np.int32)
            cv2.polylines(image, [points], isClosed=False, color=(255, 255, 0), thickness=2)

    def draw_grid(self, image, w, h, grid_size=50):
        for i in range(0, w, grid_size):
            cv2.line(image, (i, 0), (i, h), (255, 255, 255), 1, cv2.LINE_AA)
        for i in range(0, h, grid_size):
            cv2.line(image, (0, i), (w, i), (255, 255, 255), 1, cv2.LINE_AA)

    def draw_clock_face(self, image, w, h):
        center = (w // 2, h // 2)
        radius = min(center) - 20
        for i in range(1, 13):
            angle = np.deg2rad(i * 30 - 90)
            x = int(center[0] + radius * np.cos(angle))
            y = int(center[1] + radius * np.sin(angle))
            cv2.putText(image, str(i), (x-10, y+10), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)

    def draw_safety_zones(self, image, monitor):
        """Draws the safety zones on the image."""
        for zone_name, zone_params in monitor.zones.items():
            center = tuple(np.array(zone_params["center"], dtype=int))
            radius = int(zone_params["radius"])
            color = (0, 255, 0) # Green for safe
            
            # Example: make posterior capsule red
            if zone_name == "posterior_capsule":
                color = (0, 0, 255) # Red
                
            cv2.circle(image, center, radius, color, 2, cv2.LINE_AA)
            cv2.putText(image, zone_name, (center[0] - radius, center[1] - radius - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)

    def open_calibration_dialog(self):
        """Opens the calibration dialog and processes the result."""
        if not self.pupil_sizes:
            self.status_label.setText("⚠️ Please process a frame with a pupil first.")
            return
            
        dialog = CalibrationDialog(self)
        if dialog.exec():
            diameter_mm = dialog.get_diameter()
            if diameter_mm is not None:
                # For simplicity, we use the last detected pupil size for calibration.
                # A more robust approach would involve a dedicated calibration object.
                last_pupil_diameter_px = self.pupil_sizes[-1] * 2 
                if last_pupil_diameter_px > 0:
                    self.px_to_mm_ratio = diameter_mm / last_pupil_diameter_px
                    self.status_label.setText(f"✅ Calibration successful. Ratio: {self.px_to_mm_ratio:.4f} mm/px")
                    logger.info(f"Calibration successful. Ratio: {self.px_to_mm_ratio:.4f} mm/px")
                    self.log_panel.log(f"Calibration successful. Ratio: {self.px_to_mm_ratio:.4f} mm/px", "SUCCESS")
                else:
                    self.status_label.setText("❌ Calibration failed: Invalid pupil size.")
            else:
                self.status_label.setText("❌ Calibration failed: Invalid input.")

    def toggle_3d_view(self, checked):
        self.processed_video.set_3d_mode(checked)
        if checked:
            self.status_label.setText("🔬 3D Pupil Reconstruction View Enabled")
        else:
            self.status_label.setText("🖼️ Standard 2D View")

    def toggle_heatmap(self, checked):
        self.show_heatmap = checked
        if checked:
            self.status_label.setText("🔥 Dwell Time Heatmap Enabled")
        else:
            self.status_label.setText("🖼️ Standard 2D View")

    def setup_shortcuts(self):
        """Sets up keyboard shortcuts for the application."""
        play_pause_action = self.addAction("Play/Pause")
        play_pause_action.setShortcut(QKeySequence("Space"))
        play_pause_action.triggered.connect(self.toggle_playback)

        stop_action = self.addAction("Stop")
        stop_action.setShortcut(QKeySequence("Ctrl+Q"))
        stop_action.triggered.connect(self.stop_video)

        snapshot_action = self.addAction("Snapshot")
        snapshot_action.setShortcut(QKeySequence("Ctrl+S"))
        snapshot_action.triggered.connect(self.capture_snapshot)

    def init_voice_control(self):
        """Initializes voice control recognition."""
        # Placeholder for voice control library (e.g., SpeechRecognition)
        logger.info("Voice control not implemented.")
        self.log_panel.log("Voice control not implemented", "WARNING")
        pass

    def process_touch_event(self, event):
        """Processes touch events for tablet support."""
        # Placeholder for touch event handling
        logger.info("Touch support not implemented.")
        self.log_panel.log("Touch support not implemented", "WARNING")
        pass