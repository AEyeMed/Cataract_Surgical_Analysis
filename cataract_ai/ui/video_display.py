from PyQt6.QtWidgets import QWidget, QLabel, QVBoxLayout
from PyQt6.QtOpenGLWidgets import QOpenGLWidget
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPainter, QColor, QPen, QFont
from OpenGL.GL import *
from OpenGL.GLU import *

class VideoDisplayWidget(QWidget):
    """A custom widget for displaying video frames with optional 3D overlays."""
    def __init__(self, title=""):
        super().__init__()
        self.title = title
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)

        self.video_label = QLabel()
        self.video_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.video_label.setStyleSheet("""
            background-color: #1a1a1a;
            border: 2px solid #3a3a3a;
            border-radius: 8px;
        """)
        
        self.gl_widget = QOpenGLWidget()
        self.gl_widget.initializeGL = self.initializeGL
        self.gl_widget.paintGL = self.paintGL
        self.gl_widget.hide()

        self.layout.addWidget(self.video_label)
        self.layout.addWidget(self.gl_widget)

        self.setMinimumSize(400, 300)
        self.info_text = ""

    def setPixmap(self, pixmap):
        self.video_label.setPixmap(pixmap)

    def initializeGL(self):
        glClearColor(0.1, 0.1, 0.1, 1.0)
        glEnable(GL_DEPTH_TEST)

    def paintGL(self):
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        glLoadIdentity()
        gluPerspective(45, (self.width() / self.height()), 0.1, 50.0)
        glTranslatef(0.0, 0.0, -5)

        # Simple pupil 3D model
        self.draw_pupil_model()

    def draw_pupil_model(self):
        quadric = gluNewQuadric()
        gluQuadricNormals(quadric, GLU_SMOOTH)
        
        # Cornea (transparent sphere)
        glColor4f(0.8, 0.9, 1.0, 0.3)
        gluSphere(quadric, 1.5, 32, 32)

        # Iris (disk)
        glColor3f(0.2, 0.4, 0.6)
        gluDisk(quadric, 0.5, 1.5, 32, 1)

        # Pupil (black disk)
        glColor3f(0.0, 0.0, 0.0)
        gluDisk(quadric, 0, 0.5, 32, 1)

    def set_3d_mode(self, enabled):
        if enabled:
            self.video_label.hide()
            self.gl_widget.show()
        else:
            self.gl_widget.hide()
            self.video_label.show()