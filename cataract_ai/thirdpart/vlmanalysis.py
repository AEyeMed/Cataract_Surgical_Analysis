import sys
import cv2
import torch
import tempfile
import os
from pathlib import Path
from PIL import Image
import numpy as np
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QTextEdit, QLabel, QFileDialog, QProgressBar,
    QSpinBox, QComboBox, QScrollArea, QGroupBox, QMessageBox,
    QSplitter
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QPixmap, QFont
from transformers import Qwen3VLForConditionalGeneration, AutoProcessor
from qwen_vl_utils import process_vision_info


MODEL_LIST = [
    ("/media/zack/Data/Data/models/Qwen3-VL-2B-Instruct", "Qwen3-VL-2B (Fast, ~6GB VRAM)"),
    ("/media/zack/Data/Data/models/Qwen3-VL-8B-Instruct", "Qwen3-VL-8B (Balanced, ~16GB VRAM)")
]


def trim_video_ffmpeg(input_path, output_path, max_seconds=30):
    import subprocess
    cmd = [
        "ffmpeg", "-y",
        "-i", input_path,
        "-t", str(max_seconds),
        "-c:v", "copy",
        "-c:a", "copy",
        output_path
    ]
    subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    return output_path


# --------------------------------------------------------------------------------
# WORKER #1: PROCESS WHOLE VIDEO DIRECTLY
# --------------------------------------------------------------------------------

class WholeVideoWorker(QThread):
    progress = pyqtSignal(int)
    result_ready = pyqtSignal(str)
    error = pyqtSignal(str)

    def __init__(self, video_path, prompt, system_prompt, model, processor):
        super().__init__()
        self.video_path = video_path
        self.prompt = prompt
        self.system_prompt = system_prompt
        self.model = model
        self.processor = processor

    def run(self):
        try:
            messages = []
            if self.system_prompt.strip():
                messages.append({"role": "system", "content": self.system_prompt})

            messages.append({
                "role": "user",
                "content": [
                    {"type": "video", "video": self.video_path},
                    {"type": "text", "text": self.prompt}
                ]
            })

            self.progress.emit(20)

            inputs = self.processor.apply_chat_template(
                messages,
                tokenize=True,
                add_generation_prompt=True,
                return_dict=True,
                return_tensors="pt"
            )

            try:
                inputs = inputs.to(self.model.device)
            except:
                device = next(self.model.parameters()).device
                inputs = {k: (v.to(device) if hasattr(v, "to") else v) for k, v in inputs.items()}

            self.progress.emit(45)

            with torch.no_grad():
                generated_ids = self.model.generate(
                    **inputs,
                    max_new_tokens=1024,
                    do_sample=True,
                    temperature=0.7,
                    top_p=0.9
                )

            input_ids = inputs.get("input_ids", None)
            if input_ids is None:
                trimmed = generated_ids
            else:
                trimmed = [out[len(inp):] for inp, out in zip(input_ids, generated_ids)]

            decoded = self.processor.batch_decode(
                trimmed,
                skip_special_tokens=True
            )

            self.progress.emit(100)
            self.result_ready.emit(decoded[0] if decoded else "")

        except Exception as e:
            self.error.emit(str(e))


# --------------------------------------------------------------------------------
# WORKER #2: EXTRACT N FRAMES & ANALYZE
# --------------------------------------------------------------------------------

class FrameAnalysisWorker(QThread):
    progress = pyqtSignal(int)
    frame_result = pyqtSignal(int, str, str)
    finished = pyqtSignal(str)
    error = pyqtSignal(str)

    def __init__(self, video_path, prompt, system_prompt, num_frames, model, processor,
                 min_pixels, max_pixels):
        super().__init__()
        self.video_path = video_path
        self.prompt = prompt
        self.system_prompt = system_prompt
        self.num_frames = num_frames
        self.model = model
        self.processor = processor
        self.min_pixels = min_pixels
        self.max_pixels = max_pixels
        self.is_running = True

    def stop(self):
        self.is_running = False

    def extract_frames(self):
        cap = cv2.VideoCapture(self.video_path)
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        if total == 0:
            raise ValueError("Cannot read video.")

        indices = [int(i * total / self.num_frames) for i in range(self.num_frames)]
        out = []

        tmp = tempfile.mkdtemp()

        for i, idx in enumerate(indices):
            if not self.is_running:
                break

            cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
            ok, frame = cap.read()
            if not ok:
                continue

            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            img = Image.fromarray(frame)
            fp = os.path.join(tmp, f"frame_{i:04d}.jpg")
            img.save(fp, quality=95)
            out.append(fp)

        cap.release()
        return out

    def run(self):
        try:
            frames = self.extract_frames()

            for i, frame_path in enumerate(frames):
                if not self.is_running:
                    break

                messages = []
                if self.system_prompt.strip():
                    messages.append({"role": "system", "content": self.system_prompt})

                messages.append({
                    "role": "user",
                    "content": [
                        {"type": "image", "image": frame_path},
                        {"type": "text", "text": self.prompt}
                    ]
                })

                inputs = self.processor.apply_chat_template(
                    messages,
                    tokenize=True,
                    add_generation_prompt=True,
                    return_dict=True,
                    return_tensors="pt"
                )

                try:
                    inputs = inputs.to(self.model.device)
                except:
                    device = next(self.model.parameters()).device
                    inputs = {k: (v.to(device) if hasattr(v, "to") else v) for k, v in inputs.items()}

                with torch.no_grad():
                    out_ids = self.model.generate(
                        **inputs,
                        max_new_tokens=512,
                        do_sample=True,
                        temperature=0.7
                    )

                inp = inputs["input_ids"]
                trimmed = [o[len(iids):] for iids, o in zip(inp, out_ids)]
                text = self.processor.batch_decode(trimmed, skip_special_tokens=True)[0]

                self.frame_result.emit(i, frame_path, text)
                self.progress.emit(int((i+1) / len(frames) * 100))

            self.finished.emit("Done.")

        except Exception as e:
            self.error.emit(str(e))


# --------------------------------------------------------------------------------
# MAIN APP UI
# --------------------------------------------------------------------------------

class VideoAnalysisApp(QMainWindow):
    def __init__(self):
        super().__init__()

        self.video_path = None
        self.model = None
        self.processor = None
        self.worker = None
        self.frame_results = []
        self.current_model_path = MODEL_LIST[0][0]

        self.init_ui()

    # -----------------------------------------------------
    # UI
    # -----------------------------------------------------

    def init_ui(self):
        self.setWindowTitle("Video Analysis with Qwen3-VL")
        self.setGeometry(80, 80, 1500, 900)

        main = QWidget()
        self.setCentralWidget(main)
        layout = QVBoxLayout(main)

        title = QLabel("🎥 Video Analysis with Qwen3-VL")
        title.setFont(QFont("Arial", 18, QFont.Weight.Bold))
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        layout.addWidget(splitter)

        # ---------------- Left Panel -------------------

        left = QWidget()
        l = QVBoxLayout(left)

        # Upload
        g_up = QGroupBox("Video Upload")
        g_lay = QVBoxLayout()
        self.video_label = QLabel("No video selected")
        self.video_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        g_lay.addWidget(self.video_label)

        self.upload_btn = QPushButton("📁 Upload Video")
        self.upload_btn.clicked.connect(self.upload_video)
        g_lay.addWidget(self.upload_btn)
        g_up.setLayout(g_lay)
        l.addWidget(g_up)

        # Model
        g_mod = QGroupBox("Model")
        mlay = QVBoxLayout()

        self.model_combo = QComboBox()
        for _, name in MODEL_LIST:
            self.model_combo.addItem(name)
        self.model_combo.currentIndexChanged.connect(self.on_model_changed)
        mlay.addWidget(self.model_combo)

        self.load_model_btn = QPushButton("Load Selected Model")
        self.load_model_btn.clicked.connect(self.load_model)
        mlay.addWidget(self.load_model_btn)

        self.model_status = QLabel("Not loaded.")
        mlay.addWidget(self.model_status)
        g_mod.setLayout(mlay)
        l.addWidget(g_mod)

        # Frame settings
        g_frame = QGroupBox("Analysis Mode")
        flay = QVBoxLayout()

        self.analysis_mode = QComboBox()
        self.analysis_mode.addItems(["Whole Video", "Extract N Frames"])
        flay.addWidget(QLabel("Mode:"))
        flay.addWidget(self.analysis_mode)

        self.frame_spin = QSpinBox()
        self.frame_spin.setRange(1, 50)
        self.frame_spin.setValue(8)
        flay.addWidget(QLabel("Number of frames (if Extract mode):"))
        flay.addWidget(self.frame_spin)

        g_frame.setLayout(flay)
        l.addWidget(g_frame)

        # System prompt
        g_sys = QGroupBox("System Prompt")
        slay = QVBoxLayout()
        self.system_prompt = QTextEdit()
        slay.addWidget(self.system_prompt)
        g_sys.setLayout(slay)
        l.addWidget(g_sys)

        # User prompt
        g_user = QGroupBox("User Prompt")
        ulay = QVBoxLayout()
        self.user_prompt = QTextEdit()
        self.user_prompt.setText("Describe this video.")
        ulay.addWidget(self.user_prompt)
        g_user.setLayout(ulay)
        l.addWidget(g_user)

        # Buttons
        self.analyze_btn = QPushButton("Analyze")
        self.analyze_btn.clicked.connect(self.analyze_video)
        self.analyze_btn.setEnabled(False)
        l.addWidget(self.analyze_btn)

        self.stop_btn = QPushButton("Stop")
        self.stop_btn.clicked.connect(self.stop_analysis)
        self.stop_btn.setEnabled(False)
        l.addWidget(self.stop_btn)

        self.progress = QProgressBar()
        l.addWidget(self.progress)

        l.addStretch()
        splitter.addWidget(left)

        # ---------------- Right Panel -------------------

        right = QWidget()
        r = QVBoxLayout(right)

        r.addWidget(QLabel("Results"))
        self.results = QTextEdit()
        self.results.setReadOnly(True)
        r.addWidget(self.results)

        self.export_btn = QPushButton("Export")
        self.export_btn.clicked.connect(self.export_results)
        self.export_btn.setEnabled(False)
        r.addWidget(self.export_btn)

        splitter.addWidget(right)
        splitter.setSizes([450, 1050])

    # -----------------------------------------------------
    # Logic
    # -----------------------------------------------------

    def on_model_changed(self, index):
        path = MODEL_LIST[index][0]
        name = MODEL_LIST[index][1]
        self.current_model_path = path
        self.model_status.setText(f"Selected: {name}")
        self.analyze_btn.setEnabled(False)

    def load_model(self):
        try:
            if self.model:
                del self.model
            if self.processor:
                del self.processor
            torch.cuda.empty_cache()

            path = self.current_model_path

            self.model_status.setText("Loading...")
            QApplication.processEvents()

            if torch.cuda.is_available():
                dtype = torch.bfloat16
            else:
                dtype = torch.float16

            self.model = Qwen3VLForConditionalGeneration.from_pretrained(
                path,
                torch_dtype=dtype,
                device_map="auto",
                trust_remote_code=True
            )
            self.processor = AutoProcessor.from_pretrained(
                path,
                trust_remote_code=True
            )

            d = next(self.model.parameters()).device
            self.model_status.setText(f"Loaded on {d}")
            if self.video_path:
                self.analyze_btn.setEnabled(True)

        except Exception as e:
            QMessageBox.critical(self, "Load Error", str(e))
            self.model_status.setText("Load failed")

    def upload_video(self):
        fp, _ = QFileDialog.getOpenFileName(
            self, "Select video", "", "Video Files (*.mp4 *.mov *.avi *.mkv)"
        )
        if fp:
            self.video_path = fp
            name = Path(fp).name
            self.video_label.setText(f"Selected: {name}")
            if self.model:
                self.analyze_btn.setEnabled(True)

    def analyze_video(self):
        if not self.model or not self.processor:
            QMessageBox.warning(self, "Model", "Load model first.")
            return
        if not self.video_path:
            QMessageBox.warning(self, "Video", "Select video first.")
            return

        cap = cv2.VideoCapture(self.video_path)
        frames = cap.get(cv2.CAP_PROP_FRAME_COUNT)
        fps = cap.get(cv2.CAP_PROP_FPS)
        cap.release()
        dur = frames / fps if fps > 0 else 0

        if dur > 30:
            temp = os.path.join(tempfile.gettempdir(), "trimmed_tmp.mp4")
            self.video_path = trim_video_ffmpeg(self.video_path, temp, 30)
            self.video_label.setText(f"Trimmed to 30s: {Path(self.video_path).name}")

        prompt = self.user_prompt.toPlainText().strip()
        sysmsg = self.system_prompt.toPlainText().strip()

        self.results.clear()
        self.progress.setValue(0)
        self.export_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)
        self.analyze_btn.setEnabled(False)
        self.upload_btn.setEnabled(False)

        mode = self.analysis_mode.currentText()

        if mode == "Whole Video":
            self.worker = WholeVideoWorker(
                self.video_path,
                prompt,
                sysmsg,
                self.model,
                self.processor
            )
            self.worker.progress.connect(self.progress.setValue)
            self.worker.result_ready.connect(self.whole_result)
            self.worker.error.connect(self.worker_error)
            self.worker.start()

        else:
            min_px = 512 * 512
            max_px = 1024 * 1024
            n = self.frame_spin.value()

            self.worker = FrameAnalysisWorker(
                self.video_path,
                prompt,
                sysmsg,
                n,
                self.model,
                self.processor,
                min_px,
                max_px
            )
            self.worker.progress.connect(self.progress.setValue)
            self.worker.frame_result.connect(self.frame_result)
            self.worker.finished.connect(self.analysis_finished)
            self.worker.error.connect(self.worker_error)
            self.worker.start()

    def whole_result(self, text):
        self.results.append(text)
        self.finish_cleanup()

    def frame_result(self, idx, fp, txt):
        self.results.append(f"\n=== Frame {idx} ===\n{txt}")

    def analysis_finished(self, msg):
        self.results.append("\nFinished.")
        self.finish_cleanup()

    def worker_error(self, msg):
        self.results.append(f"\nError: {msg}")
        self.finish_cleanup()

    def stop_analysis(self):
        if self.worker and self.worker.isRunning():
            try:
                self.worker.stop()
            except:
                pass
            self.results.append("\nStopped by user.")
            self.finish_cleanup()

    def finish_cleanup(self):
        self.stop_btn.setEnabled(False)
        self.analyze_btn.setEnabled(True)
        self.upload_btn.setEnabled(True)
        self.export_btn.setEnabled(True)

    def export_results(self):
        txt = self.results.toPlainText()
        if not txt.strip():
            return
        fp, _ = QFileDialog.getSaveFileName(
            self, "Save", "results.txt", "Text Files (*.txt)"
        )
        if fp:
            with open(fp, "w", encoding="utf-8") as f:
                f.write(txt)

def main():
    app = QApplication(sys.argv)
    win = VideoAnalysisApp()
    win.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
