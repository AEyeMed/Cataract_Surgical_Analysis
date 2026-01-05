from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
                             QLabel, QComboBox, QSlider, QGroupBox, QScrollArea, QMenu, QMessageBox)
from PyQt6.QtCore import Qt, QPointF, QRectF, QTimer, pyqtSignal, QEasingCurve, QPropertyAnimation
from PyQt6.QtGui import QPainter, QColor, QPen, QBrush, QFont, QPainterPath, QLinearGradient
import math
import random
import math

class SceneGraphNode:
    """Represents a node in the scene graph"""
    def __init__(self, id, name, type, position, velocity=(0, 0)):
        self.id = id
        self.name = name
        self.type = type  # 'instrument', 'hand', 'tissue', 'anatomical', 'target'
        self.position = position  # (x, y)
        self.velocity = velocity  # (vx, vy) for motion analysis
        self.relationships = []  # List of (target_id, relationship_type, strength)
        self.size = 10
        self.color = self._get_color_by_type()
        
    def _get_color_by_type(self):
            colors = {
                'instrument': QColor(80, 180, 255),   # Bright Blue
                'hand': QColor(255, 160, 80),         # Orange
                'tissue': QColor(255, 100, 140),      # Pink-Red
                'anatomical': QColor(100, 220, 150),  # Neon Green
                'structure': QColor(255, 100, 255),   # Magenta for anatomical structures
                'target': QColor(255, 220, 60),        # Yellow
            }
            return colors.get(self.type, QColor(200, 200, 200))
    
    def add_relationship(self, target_id, rel_type, strength=1.0):
        """Add a relationship to another node"""
        self.relationships.append((target_id, rel_type, strength))


class SceneGraphCanvas(QWidget):
    node_clicked = pyqtSignal(str)
    node_moved = pyqtSignal(str, tuple)
    drag_started = pyqtSignal()
    drag_ended = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.nodes = {}
        self.show_motion_trails = True
        self.show_relationships = True
        self.motion_history = {}
        self.selected_node = None
        self.dragging_node = None
        self.drag_offset = QPointF(0, 0)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

        # For zoom & pan
        self.scale_factor = 1.0
        self.pan_offset = QPointF(0, 0)
        self.panning = False
        self.pan_start = QPointF(0, 0)
        
        # For smooth zoom to node
        self.target_scale = 1.0
        self.target_pan = QPointF(0, 0)
        self.animating = False

        # Animation
        self.animation_timer = QTimer()
        self.animation_timer.timeout.connect(self.update_motion)
        self.animation_frame = 0
        self.is_dragging = False
        
        # Smooth animation timer
        self.smooth_timer = QTimer()
        self.smooth_timer.timeout.connect(self.smooth_zoom_step)

    def set_nodes(self, nodes):
        self.nodes = {node.id: node for node in nodes}
        for node_id in self.nodes:
            self.motion_history[node_id] = []
        self.update()

    def start_animation(self):
        if not self.is_dragging:
            self.animation_timer.start(50)

    def stop_animation(self):
        self.animation_timer.stop()

    def update_motion(self):
        if self.is_dragging or self.dragging_node:
            return

        self.animation_frame += 1
        for node_id, node in self.nodes.items():
            if node.velocity != (0, 0):
                time_factor = self.animation_frame * 0.1
                noise_x = math.sin(time_factor + node.id) * 2
                noise_y = math.cos(time_factor * 0.7 + node.id) * 2

                new_x = node.position[0] + node.velocity[0] + noise_x
                new_y = node.position[1] + node.velocity[1] + noise_y

                new_x = max(50, min(self.width() - 50, new_x))
                new_y = max(50, min(self.height() - 50, new_y))

                # Keep only last 10 positions
                if len(self.motion_history[node_id]) >= 10:
                    self.motion_history[node_id].pop(0)
                self.motion_history[node_id].append(node.position)

                node.position = (new_x, new_y)
        self.update()

    def fit_graph_to_view(self):
        """Fit the entire graph into view with padding"""
        if not self.nodes:
            return

        xs = [node.position[0] for node in self.nodes.values()]
        ys = [node.position[1] for node in self.nodes.values()]
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)

        graph_width = max_x - min_x
        graph_height = max_y - min_y

        if graph_width == 0: graph_width = 100
        if graph_height == 0: graph_height = 100

        padding = 100
        target_width = graph_width + padding
        target_height = graph_height + padding

        scale_x = self.width() / target_width
        scale_y = self.height() / target_height
        self.target_scale = min(scale_x, scale_y) * 0.9  # Slight margin

        center_x = (min_x + max_x) / 2
        center_y = (min_y + max_y) / 2

        self.target_pan = QPointF(
            self.width() / (2 * self.target_scale) - center_x,
            self.height() / (2 * self.target_scale) - center_y
        )

        self.animating = True
        self.smooth_timer.start(16)

    def smooth_zoom_step(self):
        """Smooth interpolation for zoom animation"""
        if not self.animating:
            return
        
        lerp_speed = 0.15
        self.scale_factor += (self.target_scale - self.scale_factor) * lerp_speed
        self.pan_offset += (self.target_pan - self.pan_offset) * lerp_speed
        
        if (abs(self.scale_factor - self.target_scale) < 0.01 and 
            (self.target_pan - self.pan_offset).manhattanLength() < 1):
            self.scale_factor = self.target_scale
            self.pan_offset = self.target_pan
            self.animating = False
            self.smooth_timer.stop()
        
        self.update()

    def screen_to_world(self, pos):
        """Convert screen position to world (graph) coordinates"""
        return QPointF(pos.x() / self.scale_factor - self.pan_offset.x(),
                       pos.y() / self.scale_factor - self.pan_offset.y())

    def world_to_screen(self, point):
        """Convert world point to screen"""
        return QPointF((point[0] + self.pan_offset.x()) * self.scale_factor,
                       (point[1] + self.pan_offset.y()) * self.scale_factor)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # Cyberpunk/tech gradient background
        gradient = QLinearGradient(0, 0, self.width(), self.height())
        gradient.setColorAt(0, QColor(15, 20, 35))      # Dark blue
        gradient.setColorAt(0.5, QColor(20, 25, 45))    # Mid blue
        gradient.setColorAt(1, QColor(25, 15, 40))      # Dark purple
        painter.fillRect(self.rect(), QBrush(gradient))
        
        # Grid pattern for tech feel
        self._draw_grid(painter)

        # Apply transform for zoom/pan
        transform = painter.transform()
        painter.translate(self.pan_offset.x() * self.scale_factor,
                          self.pan_offset.y() * self.scale_factor)
        painter.scale(self.scale_factor, self.scale_factor)

        if self.show_motion_trails:
            self._draw_motion_trails(painter)
        if self.show_relationships:
            self._draw_relationships(painter)
        self._draw_nodes(painter)

        # Reset transform to draw legend in screen space
        painter.setTransform(transform)
        # self._draw_legend(painter)
    
    def _draw_grid(self, painter):
        """Draw a subtle tech grid in the background"""
        painter.setPen(QPen(QColor(40, 50, 70, 80), 1))
        grid_size = 40
        
        for x in range(0, self.width(), grid_size):
            painter.drawLine(x, 0, x, self.height())
        for y in range(0, self.height(), grid_size):
            painter.drawLine(0, y, self.width(), y)

    def _draw_motion_trails(self, painter):
        for node_id, history in self.motion_history.items():
            if len(history) < 2 or node_id not in self.nodes:
                continue
            node = self.nodes[node_id]
            path = QPainterPath()
            path.moveTo(*history[0])
            for i, pos in enumerate(history[1:], 1):
                path.lineTo(*pos)
                alpha = int(255 * (i / len(history)) * 0.5)
                color = QColor(node.color)
                color.setAlpha(alpha)
                pen = QPen(color, 3)
                painter.setPen(pen)
                painter.drawPath(path)

    def _draw_relationships(self, painter):
        styles = {
            'interacting':    (Qt.PenStyle.SolidLine,     2, QColor(0, 255, 200)),      # Cyan
            'approaching':    (Qt.PenStyle.DashLine,     2, QColor(255, 180, 0)),      # Orange
            'tracking':       (Qt.PenStyle.DotLine,      2, QColor(100, 150, 255)),    # Blue
            'avoiding':       (Qt.PenStyle.DashDotLine,  2, QColor(255, 80, 120)),     # Pink
            
            # Surgical/action relationships — assign unique styles
            'incising':       (Qt.PenStyle.SolidLine,     3, QColor(255, 0, 0)),        # Red, bold
            'grasping':       (Qt.PenStyle.DashLine,      2, QColor(0, 200, 0)),        # Green
            'implanting':     (Qt.PenStyle.DashDotDotLine,2, QColor(180, 0, 255)),      # Purple
            'targeting':      (Qt.PenStyle.SolidLine,     2, QColor(255, 255, 0)),      # Yellow
            'aspirate':       (Qt.PenStyle.DotLine,       2, QColor(0, 255, 255)),      # Aqua
        }
        for node in self.nodes.values():
            for target_id, rel_type, strength in node.relationships:
                if target_id not in self.nodes:
                    continue
                target = self.nodes[target_id]
                style = styles.get(rel_type, (Qt.PenStyle.SolidLine, 1, QColor(150, 150, 150)))
                color = style[2]
                pen = QPen(color, int(style[1] * strength))
                pen.setStyle(style[0])
                painter.setPen(pen)
                start = QPointF(*node.position)
                end = QPointF(*target.position)
                painter.drawLine(start, end)
                self._draw_arrowhead(painter, start, end, color)

                # ✅ Only skip LABEL for very short edges, not the line itself
                if not self.show_relationships:
                    continue

                dx = end.x() - start.x()
                dy = end.y() - start.y()
                length = math.hypot(dx, dy)
                if length < 20:  # Skip label, but keep line
                    continue

                # Midpoint
                mid_x = (start.x() + end.x()) / 2
                mid_y = (start.y() + end.y()) / 2

                # Offset perpendicular to the edge
                offset = 3
                nx = -dy / length * offset
                ny = dx / length * offset
                label_x = mid_x + nx
                label_y = mid_y + ny

                font = QFont("Arial", 4, QFont.Weight.Thin)
                painter.setFont(font)
                text_color = color.lighter(130)
                text_color.setAlpha(220)
                painter.setPen(QPen(text_color))
                painter.drawText(QPointF(label_x, label_y), rel_type)

    def _draw_arrowhead(self, painter, start, end, color):
        # Enable smooth rendering
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        
        # Compute line angle
        dx = end.x() - start.x()
        dy = end.y() - start.y()
        angle = math.atan2(dy, dx)

        # Arrowhead proportions
        arrow_length = 12.0
        arrow_width = 7.0

        sin_a = math.sin(angle)
        cos_a = math.cos(angle)

        # Tip of the arrow
        tip = end

        # Base of arrowhead
        base_x = end.x() - arrow_length * cos_a
        base_y = end.y() - arrow_length * sin_a

        # Perpendicular offsets for arrow width
        perp_x = -sin_a * arrow_width / 2
        perp_y = cos_a * arrow_width / 2

        p1 = QPointF(base_x + perp_x, base_y + perp_y)
        p2 = QPointF(base_x - perp_x, base_y - perp_y)

        # Curved arrowhead path (slightly smoother look)
        path = QPainterPath()
        path.moveTo(tip)
        path.quadTo(QPointF(base_x, base_y), p1)
        path.lineTo(p2)
        path.quadTo(QPointF(base_x, base_y), tip)
        path.closeSubpath()

        # Soft gradient brush for a "beautiful" 3D feel
        gradient = QLinearGradient(tip, QPointF(base_x, base_y))
        gradient.setColorAt(0, color.lighter(130))
        gradient.setColorAt(1, color.darker(150))

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(gradient))
        painter.drawPath(path)


    def _draw_nodes(self, painter):
        for node in self.nodes.values():
            x, y = node.position
            
            # Glow effect for selected node
            if self.selected_node == node.id:
                glow_color = node.color.lighter(150)
                glow_color.setAlpha(100)
                for i in range(3):
                    painter.setPen(QPen(glow_color, 4 - i))
                    painter.setBrush(Qt.BrushStyle.NoBrush)
                    painter.drawEllipse(QPointF(x, y), node.size/2 + i*5, node.size/2 + i*5)
                
                painter.setPen(QPen(QColor(255, 255, 100), 3))
                painter.setBrush(QBrush(node.color.lighter(130)))
            else:
                painter.setPen(QPen(QColor(200, 200, 200), 2))
                painter.setBrush(QBrush(node.color))
            
            painter.drawEllipse(QPointF(x, y), node.size/2, node.size/2)

            # Velocity vector
            if node.velocity != (0, 0):
                vx, vy = node.velocity
                scale = 10
                end = QPointF(x + vx * scale, y + vy * scale)
                painter.setPen(QPen(QColor(255, 50, 100), 2))
                painter.drawLine(QPointF(x, y), end)
                self._draw_arrowhead(painter, QPointF(x, y), end, QColor(255, 50, 100))

            # Node label — smaller font + elided if too long
            painter.setPen(QPen(QColor(255, 255, 255)))
            font = QFont("Arial", 3, QFont.Weight.Thin)  # Reduced from 9 → 7
            painter.setFont(font)
            text_rect = QRectF(x - 50, y + node.size/2 + 5, 100, 16)
            elided_text = painter.fontMetrics().elidedText(node.name, Qt.TextElideMode.ElideRight, int(text_rect.width()))
            painter.drawText(text_rect, Qt.AlignmentFlag.AlignCenter, elided_text)

    def _draw_legend(self, painter):
        # Define all node types with correct colors
        node_types = [
            ('Instrument', QColor(80, 180, 255)),
            ('Hand', QColor(255, 160, 80)),
            ('Tissue', QColor(255, 100, 140)),
            ('Anatomical', QColor(100, 220, 150)),
            ('Structure', QColor(255, 100, 255)),   # ✅ Now included!
            ('Target', QColor(255, 220, 60))        # ✅ Also included
        ]
        
        relationship_types = [
            ('interacting', QColor(0, 255, 200), Qt.PenStyle.SolidLine),
            ('approaching', QColor(255, 180, 0), Qt.PenStyle.DashLine),
            ('tracking', QColor(100, 150, 255), Qt.PenStyle.DotLine),
            ('avoiding', QColor(255, 80, 120), Qt.PenStyle.DashDotLine),
            
            # Surgical/action relationships — assign unique styles
            ('incising', QColor(255, 0, 0), Qt.PenStyle.SolidLine),
            ('grasping', QColor(0, 200, 0), Qt.PenStyle.DashLine),
            ('implanting', QColor(180, 0, 255), Qt.PenStyle.DashDotDotLine),
            ('targeting', QColor(255, 255, 0), Qt.PenStyle.SolidLine),
            ('aspirate', QColor(0, 255, 255), Qt.PenStyle.DotLine)
        ]
     # Aqua


        # Calculate legend height dynamically
        line_height = 16
        node_count = len(node_types)
        rel_count = len(relationship_types)
        legend_height = 30 + node_count * line_height + 10 + rel_count * line_height + 10
        legend_width = 200

        legend_x, legend_y = 10, 10
        painter.setPen(QPen(QColor(100, 200, 255, 200)))
        painter.setBrush(QBrush(QColor(20, 30, 50, 220)))
        painter.drawRoundedRect(legend_x, legend_y, legend_width, legend_height, 8, 8)
        
        font = QFont("Arial", 8)
        painter.setFont(font)
        painter.setPen(QPen(QColor(200, 220, 255)))
        
        y = legend_y + 20
        painter.drawText(legend_x + 5, y, "Node Types:")
        y += 10
        for name, color in node_types:
            painter.setBrush(QBrush(color))
            painter.setPen(QPen(color.lighter(120), 2))
            painter.drawEllipse(legend_x + 10, y - 4, 8, 8)
            painter.setPen(QPen(QColor(200, 220, 255)))
            painter.drawText(legend_x + 25, y + 4, name)
            y += line_height

        y += 5
        painter.drawText(legend_x + 5, y, "Relationships:")
        y += 10
        for name, color, style in relationship_types:
            pen = QPen(color, 2)
            pen.setStyle(style)
            painter.setPen(pen)
            painter.drawLine(legend_x + 10, y + 2, legend_x + 30, y + 2)
            painter.setPen(QPen(QColor(200, 220, 255)))
            painter.drawText(legend_x + 35, y + 4, name)
            y += line_height

    def mousePressEvent(self, event):
        pos = self.screen_to_world(event.pos())

        if event.button() == Qt.MouseButton.LeftButton:
            for node_id, node in self.nodes.items():
                dist = math.sqrt((pos.x() - node.position[0])**2 + (pos.y() - node.position[1])**2)
                if dist <= node.size / 2:
                    self.dragging_node = node_id
                    self.drag_offset = QPointF(node.position[0] - pos.x(), node.position[1] - pos.y())
                    self.selected_node = node_id
                    self.is_dragging = True
                    self.stop_animation()
                    self.node_clicked.emit(str(node_id))
                    self.update()
                    self.drag_started.emit()
                    return
            
            self.panning = True
            self.pan_start = event.pos()
            self.setCursor(Qt.CursorShape.ClosedHandCursor)

        elif event.button() == Qt.MouseButton.RightButton:
            for node_id, node in self.nodes.items():
                dist = math.sqrt((pos.x() - node.position[0])**2 + (pos.y() - node.position[1])**2)
                if dist <= node.size / 2:
                    self.show_node_context_menu(event.globalPosition().toPoint(), node_id)
                    return

        self.selected_node = None
        self.update()

    def mouseDoubleClickEvent(self, event):
        """Double-click on a node → fit its connected subgraph to view"""
        pos = self.screen_to_world(event.pos())
        for node_id, node in self.nodes.items():
            dist = math.sqrt((pos.x() - node.position[0])**2 + (pos.y() - node.position[1])**2)
            if dist <= node.size / 2:
                # Double-clicked on a node → fit its subgraph
                component = self.get_connected_component(node_id)
                self.fit_subgraph_to_view(component)
                return
        # Optional: if double-click on empty space, fit full graph
        # self.fit_graph_to_view()

    def get_connected_component(self, start_node_id):
        """Get all node IDs in the connected component (undirected) containing start_node_id"""
        if start_node_id not in self.nodes:
            return set()

        visited = set()
        stack = [start_node_id]

        # Build adjacency list (undirected)
        adj = {}
        for nid, node in self.nodes.items():
            adj[nid] = set()
        for nid, node in self.nodes.items():
            for target_id, _, _ in node.relationships:
                if target_id in adj:
                    adj[nid].add(target_id)
                    adj[target_id].add(nid)  # undirected

        while stack:
            current = stack.pop()
            if current in visited:
                continue
            visited.add(current)
            for neighbor in adj.get(current, []):
                if neighbor not in visited:
                    stack.append(neighbor)
        return visited

    def fit_subgraph_to_view(self, node_ids):
        """Fit the given set of nodes into view"""
        if not node_ids or not self.nodes:
            return

        xs = []
        ys = []
        for nid in node_ids:
            if nid in self.nodes:
                x, y = self.nodes[nid].position
                xs.append(x)
                ys.append(y)

        if not xs or not ys:
            return

        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)

        width = max_x - min_x
        height = max_y - min_y

        if width == 0: width = 100
        if height == 0: height = 100

        padding = 80
        target_width = width + padding
        target_height = height + padding

        scale_x = self.width() / target_width
        scale_y = self.height() / target_height
        self.target_scale = min(scale_x, scale_y) * 0.95

        center_x = (min_x + max_x) / 2
        center_y = (min_y + max_y) / 2

        self.target_pan = QPointF(
            self.width() / (2 * self.target_scale) - center_x,
            self.height() / (2 * self.target_scale) - center_y
        )

        self.animating = True
        self.smooth_timer.start(16)

    def mouseMoveEvent(self, event):
        if self.dragging_node:
            pos = self.screen_to_world(event.pos())
            new_x = pos.x() + self.drag_offset.x()
            new_y = pos.y() + self.drag_offset.y()
            new_x = max(0, min(self.width(), new_x))
            new_y = max(0, min(self.height(), new_y))
            self.nodes[self.dragging_node].position = (new_x, new_y)
            self.node_moved.emit(str(self.dragging_node), (new_x, new_y))
            self.update()
        elif self.panning:
            delta = event.pos() - self.pan_start
            self.pan_offset += QPointF(delta.x() / self.scale_factor, delta.y() / self.scale_factor)
            self.pan_start = event.pos()
            self.update()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.dragging_node = None
            self.is_dragging = False
            self.drag_ended.emit()
            if self.panning:
                self.panning = False
                self.setCursor(Qt.CursorShape.ArrowCursor)

    def wheelEvent(self, event):
        """Zoom in/out with mouse wheel"""
        if event.angleDelta().y() > 0:
            self.scale_factor *= 1.1
        else:
            self.scale_factor /= 1.1
        self.scale_factor = max(0.2, min(self.scale_factor, 5.0))
        self.update()

    def show_node_context_menu(self, global_pos, node_id):
        menu = QMenu()
        edit_action = menu.addAction("Edit Node")
        delete_action = menu.addAction("Delete Node")
        action = menu.exec(global_pos)
        if action == edit_action:
            print(f"Edit node {node_id}")
        elif action == delete_action:
            if node_id in self.nodes:
                del self.nodes[node_id]
                if self.selected_node == node_id:
                    self.selected_node = None

                # 🔥 Remove all relationships pointing to this node
                for other_node in self.nodes.values():
                    other_node.relationships = [
                        (tid, rtype, strength)
                        for (tid, rtype, strength) in other_node.relationships
                        if tid != node_id
                    ]

                if node_id in self.motion_history:
                    del self.motion_history[node_id]
                self.update()

    def add_or_update_node(self, root_name, node_name, position, velocity=(0, 0), relationship_type="interacting", strength=1.0):
        """
        Creates or updates a node and links it from root_name.
        Returns the new/updated node ID.
        """
        # Find root node by name
        root_node = None
        for node in self.nodes.values():
            if node.name == root_name:
                root_node = node
                break
        if root_node is None:
            raise ValueError(f"Root node '{root_name}' not found.")

        # Check if node_name already exists
        existing_node = None
        for node in self.nodes.values():
            if node.name == node_name:
                existing_node = node
                break

        if existing_node:
            # Update position and velocity
            existing_node.position = position
            existing_node.velocity = velocity
            node_id = existing_node.id
        else:
            # Create new node
            new_id = max(self.nodes.keys(), default=0) + 1
            new_type = "target"  # default new nodes as 'target'
            new_node = SceneGraphNode(new_id, node_name, new_type, position, velocity)
            self.nodes[new_id] = new_node
            self.motion_history[new_id] = []
            node_id = new_id

        # Add/update relationship from root to this node
        rel_exists = False
        for i, (tid, rtype, _) in enumerate(root_node.relationships):
            if tid == node_id and rtype == relationship_type:
                root_node.relationships[i] = (node_id, relationship_type, strength)
                rel_exists = True
                break
        if not rel_exists:
            root_node.add_relationship(node_id, relationship_type, strength)

        self.update()
        return node_id


class SceneGraphVisualization(QWidget):
    def __init__(self):
        super().__init__()
        self.is_playing = False
        self.init_ui()
        self.load_fake_data()
        self.canvas.drag_started.connect(self.on_drag_start)
        self.canvas.drag_ended.connect(self.on_drag_end)

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(5)
        layout.setContentsMargins(5, 5, 5, 5)

        # Title
        title = QLabel("Scene Graph - Motion Analysis")
        title.setFont(QFont("Arial", 14, QFont.Weight.Bold))
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("color: #00d4ff; padding: 5px;")
        layout.addWidget(title)

        # Canvas (main view)
        self.canvas = SceneGraphCanvas()
        self.canvas.node_clicked.connect(self.on_node_clicked)
        self.canvas.node_moved.connect(self.on_node_moved)
        layout.addWidget(self.canvas, stretch=1)

        # Control buttons
        controls_layout = QHBoxLayout()
        controls_layout.setSpacing(5)
        
        self.play_btn = QPushButton("▶ Play")
        self.play_btn.clicked.connect(self.toggle_playback)
        
        self.reset_btn = QPushButton("↻ Reset")
        self.reset_btn.clicked.connect(self.reset_scene)
        
        self.trails_btn = QPushButton("Trails: ON")
        self.trails_btn.setCheckable(True)
        self.trails_btn.setChecked(True)
        self.trails_btn.clicked.connect(self.toggle_trails)
        
        self.relationships_btn = QPushButton("Relations: ON")
        self.relationships_btn.setCheckable(True)
        self.relationships_btn.setChecked(True)
        self.relationships_btn.clicked.connect(self.toggle_relationships)

        # 🔥 NEW: Test button for add_or_update_node
        self.test_btn = QPushButton("🧪 Add Test Node")
        self.test_btn.clicked.connect(self.add_test_node)

        controls_layout.addWidget(self.play_btn)
        controls_layout.addWidget(self.reset_btn)
        controls_layout.addWidget(self.trails_btn)
        controls_layout.addWidget(self.relationships_btn)
        controls_layout.addWidget(self.test_btn)
        controls_layout.addStretch()
        
        layout.addLayout(controls_layout)

    def on_drag_start(self):
        self.was_playing_before_drag = self.is_playing
        if self.is_playing:
            self.toggle_playback()

    def on_drag_end(self):
        if getattr(self, 'was_playing_before_drag', False):
            self.toggle_playback()
            self.was_playing_before_drag = False
    


    def create_cataract_graph(self, results):
        """
        Builds a surgical knowledge graph from detection results.
        Processes both tools and anatomical structures (lens, cornea, pupil).
        Only updates when positions change significantly.
        """
        # Initialize tracking dict if it doesn't exist
        if not hasattr(self, 'previous_tools_state'):
            self.previous_tools_state = {}
        
        tools_tip = results.get('tools_tip', {})
        if not isinstance(tools_tip, dict):
            return

        eye_center = results.get('eye_center', (0, 0))
        eye_radius = results.get('pupil_radius', 0)
        # Get full class names
        full_class_dict = tools_tip.get('class_names', {})
        
        # Collect all detected objects (tools + anatomical structures)
        all_objects = {}
        
        # Add tools from tools_tip
        for tool_name, pos in tools_tip.items():
            if tool_name == 'class_names':
                continue
            if pos is not None and isinstance(pos, (list, tuple)) and len(pos) >= 2:
                all_objects[tool_name] = pos
        
        # Add anatomical structures from full_class_dict
        for idx, class_name in full_class_dict.items():
            # Look for anatomical structures
            if class_name.lower() in ['lens', 'cornea', 'pupil', 'chamber', 'capsule', 'cortex', 'vitreous', 'iol']:
                obj_data = results.get(class_name)
                if obj_data is not None:
                    all_objects[class_name] = eye_center

        # Check if we need to update (position changed > threshold)
        UPDATE_THRESHOLD = 5  # pixels
        needs_update = False
        
        # Check for new or removed objects
        current_objects = set(all_objects.keys())
        previous_objects = set(self.previous_tools_state.keys())
        
        if current_objects != previous_objects:
            needs_update = True
            # Clear nodes for removed objects
            removed_objects = previous_objects - current_objects
            for obj_name in removed_objects:
                # Find and remove node by name
                node_to_remove = None
                for node_id, node in list(self.canvas.nodes.items()):
                    if node.name == obj_name:
                        node_to_remove = node_id
                        break
                if node_to_remove is not None:
                    del self.canvas.nodes[node_to_remove]
                    if node_to_remove in self.canvas.motion_history:
                        del self.canvas.motion_history[node_to_remove]
                del self.previous_tools_state[obj_name]
        
        # Check for position changes
        for obj_name, pos in all_objects.items():
            if pos is None or not isinstance(pos, (list, tuple)) or len(pos) < 2:
                continue
            
            prev_pos = self.previous_tools_state.get(obj_name)
            if prev_pos is None:
                needs_update = True
                break
            
            try:
                x, y = float(pos[0]), float(pos[1])
                prev_x, prev_y = prev_pos
                if abs(x - prev_x) > UPDATE_THRESHOLD or abs(y - prev_y) > UPDATE_THRESHOLD:
                    needs_update = True
                    break
            except (TypeError, ValueError):
                continue
        
        if not needs_update:
            return  # Skip update if nothing changed significantly

        # If first time or root doesn't exist, initialize
        if 0 not in self.canvas.nodes:
            self.canvas.nodes.clear()
            self.canvas.motion_history.clear()
            self.canvas.selected_node = None
            
            root_node = SceneGraphNode(0, "SurgicalScene", "anatomical", 
                                    (self.canvas.width() // 2, self.canvas.height() // 2), (0, 0))
            self.canvas.nodes[0] = root_node
            self.canvas.motion_history[0] = []

        detected_objects = []
        anatomical_structures = []

        # Process all detected objects and update positions
        for obj_name, pos in all_objects.items():
            if pos is None or not isinstance(pos, (list, tuple)) or len(pos) < 2:
                continue

            try:
                x, y = float(pos[0]), float(pos[1])
                self.previous_tools_state[obj_name] = (x, y)
            except (TypeError, ValueError):
                continue
            
            # Determine node type based on name
            obj_lower = obj_name.lower()
            if any(keyword in obj_lower for keyword in ['knife', 'forceps', 'tip', 'injector', 'forceps',
                                                        'aspiration', 'spatula', 'gauge', 
                                                        'vitrector', 'needle', 'cannula', 'hook']):
                node_type = 'instrument'
                detected_objects.append({
                    'name': obj_name,
                    'position': (x, y),
                    'type': node_type
                })
            elif any(keyword in obj_lower for keyword in ['lens', 'cornea', 'pupil', 'chamber', 
                                                            'capsule', 'cortex', 'vitreous', 
                                                            'tissue', 'iol']):
                node_type = 'structure'
                anatomical_structures.append({
                    'name': obj_name,
                    'position': eye_center,
                    'type': node_type
                })
            else:
                node_type = 'target'
                detected_objects.append({
                    'name': obj_name,
                    'position': (x, y),
                    'type': node_type
                })

            # Add or update node
            self.canvas.add_or_update_node(
                root_name="SurgicalScene",
                node_name=obj_name,
                position=(x, y),
                velocity=(0, 0),
                relationship_type="",
                strength=0.6
            )
        
        # Create relationships between instruments and anatomical structures
        # (e.g., phaco tip near lens, forceps near cornea)
        for tool in detected_objects:
            if tool['type'] == 'instrument':
                for structure in anatomical_structures:
                    # Calculate distance
                    tx, ty = tool['position']
                    sx, sy = structure['position']
                    distance = ((tx - sx) ** 2 + (ty - sy) ** 2) ** 0.5
                    
                    # If tool is close to structure (within 100 pixels), create relationship
                    PROXIMITY_THRESHOLD = 500
                    if distance < PROXIMITY_THRESHOLD:
                        # Determine relationship type
                        tool_lower = tool['name'].lower()
                        structure_lower = structure['name'].lower()
                        
                        if 'phaco' in tool_lower or 'aspiration' in tool_lower:
                            if 'lens' in structure_lower or 'cornea' in structure_lower:
                                if distance < eye_radius:
                                    relation = "aspirate"
                                else:
                                    relation = "near"
                            elif 'capsule' in structure_lower:
                                relation = "near"
                            else:
                                relation = "targeting"
                        elif 'forceps' in tool_lower:
                            relation = "grasping"
                        elif 'injector' in tool_lower and 'lens' in structure_lower:
                            relation = "implanting"
                        elif 'knife' in tool_lower and 'cornea' in structure_lower :
                            if  distance < eye_radius:
                                relation = "incising"
                            else:
                                relation = "near"
                        else:
                            relation = "near"
                        
                        # Add relationship edge
                        strength = max(0.6, 1.0 - (distance / PROXIMITY_THRESHOLD))
                        self.canvas.add_or_update_node(
                            root_name=structure['name'],
                            node_name=tool['name'],
                            position=tool['position'],
                            velocity=(0, 0),
                            relationship_type=relation,
                            strength=strength
                        )
                    
                             
                                 
    def load_fake_data(self):
        nodes = [
            SceneGraphNode(1, "Scalpel", "instrument", (200, 150), (0.5, 0.3)),
            SceneGraphNode(2, "Forceps", "instrument", (350, 200), (0.3, -0.2)),
            SceneGraphNode(3, "Left Hand", "hand", (150, 300), (0.2, 0.1)),
            SceneGraphNode(4, "Right Hand", "hand", (400, 320), (-0.1, 0.2)),
            SceneGraphNode(5, "Target Tissue", "tissue", (300, 400), (0, 0)),
            SceneGraphNode(6, "Organ", "anatomical", (500, 350), (0, 0)),
        ]
        nodes[0].add_relationship(5, "approaching", 0.8)
        nodes[0].add_relationship(3, "tracking", 0.6)
        nodes[1].add_relationship(6, "interacting", 1.0)
        nodes[1].add_relationship(4, "tracking", 0.7)
        nodes[2].add_relationship(1, "tracking", 0.6)
        nodes[3].add_relationship(2, "tracking", 0.7)
        nodes[4].add_relationship(1, "avoiding", 0.5)

        self.canvas.set_nodes(nodes)

    def toggle_playback(self):
        self.is_playing = not self.is_playing
        if self.is_playing:
            self.canvas.is_playing = True
            self.canvas.start_animation()
            self.play_btn.setText("⏸ Pause")
        else:
            self.canvas.is_playing = False
            self.canvas.stop_animation()
            self.play_btn.setText("▶ Play")

    def reset_scene(self):
        self.is_playing = False
        self.canvas.is_playing = False
        self.canvas.stop_animation()
        self.play_btn.setText("▶ Play")
        self.canvas.scale_factor = 1.0
        self.canvas.pan_offset = QPointF(0, 0)
        self.load_fake_data()

    def toggle_trails(self):
        self.canvas.show_motion_trails = self.trails_btn.isChecked()
        self.trails_btn.setText(f"Trails: {'ON' if self.trails_btn.isChecked() else 'OFF'}")
        self.canvas.update()

    def toggle_relationships(self):
        self.canvas.show_relationships = self.relationships_btn.isChecked()
        self.relationships_btn.setText(f"Relations: {'ON' if self.relationships_btn.isChecked() else 'OFF'}")
        self.canvas.update()

    def on_node_clicked(self, node_id):
        pass

    def on_node_moved(self, node_id, pos):
        pass

    def add_test_node(self):
        """Test function to demonstrate add_or_update_node"""
        try:
            new_id = self.canvas.add_or_update_node(
                root_name="Scalpel",
                node_name="New Tissue",
                position=(280, 180),
                velocity=(0.1, 0.2),
                relationship_type="interacting",
                strength=0.9
            )
            QMessageBox.information(self, "Success", f"Node added/updated with ID: {new_id}")
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))


if __name__ == "__main__":
    from PyQt6.QtWidgets import QApplication
    import sys
    
    app = QApplication(sys.argv)
    
    window = SceneGraphVisualization()
    window.setWindowTitle("Scene Graph Visualization")
    window.resize(1200, 900)
    window.show()
    
    sys.exit(app.exec())