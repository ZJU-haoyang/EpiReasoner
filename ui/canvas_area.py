# canvas_area.py
from PyQt5.QtWidgets import QVBoxLayout, QHBoxLayout, QSpinBox
from ui.localized_widgets import QWidget, QPushButton, QLabel
from PyQt5.QtCore import Qt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import matplotlib.patches as patches

def create_canvas_area(parent):
    container = QWidget()
    layout = QVBoxLayout(container)
    layout.setContentsMargins(8, 8, 8, 8)
    layout.setSpacing(8)
    
    # 顶部：显示当前图像序号
    top_nav_container = QWidget()
    top_nav_layout = QHBoxLayout(top_nav_container)
    top_nav_layout.setContentsMargins(0, 0, 0, 0)
    
    parent.image_nav_label = QLabel("📸 Image: 0/0")
    parent.image_nav_label.setObjectName("imageNavLabel")
    parent.image_nav_label.setAlignment(Qt.AlignCenter)
    parent.image_nav_label.setStyleSheet("font-weight: bold; color: #475569; font-size: 14px;")
    top_nav_layout.addWidget(parent.image_nav_label)
    
    layout.addWidget(top_nav_container)
    
    # 中间：Matplotlib 画布
    from ui.widegets import MplCanvas
    parent.canvas = MplCanvas(parent=container)
    parent.canvas.ax.set_anchor('C')
    
    # 交互事件
    parent.canvas.mpl_connect('button_press_event', parent.on_press)
    parent.canvas.mpl_connect('motion_notify_event', parent.on_motion)
    parent.canvas.mpl_connect('button_release_event', parent.on_release)
    parent.canvas.mpl_connect('scroll_event', parent.on_scroll)
    
    parent.canvas.drawn_boxes = []
    parent.canvas.current_rect = None
    parent.canvas.instance_annotations = []
    parent.canvas.instance_boxes_patches = []
    
    layout.addWidget(parent.canvas, stretch=1)
    
    # 底部：导航控制栏
    bottom_nav_container = QWidget()
    bottom_nav_layout = QHBoxLayout(bottom_nav_container)
    bottom_nav_layout.setContentsMargins(0, 10, 0, 0)
    
    # 上一张按钮
    parent.prev_image_btn = QPushButton("◀ Previous")
    parent.prev_image_btn.setObjectName("prevImageBtn")
    parent.prev_image_btn.setFixedWidth(100)
    parent.prev_image_btn.clicked.connect(parent.segmentation_manager.on_prev_image)
    parent.prev_image_btn.setEnabled(False)
    bottom_nav_layout.addWidget(parent.prev_image_btn)
    
    # 添加弹性空间，让导航控件居中
    bottom_nav_layout.addStretch(1)
    
    # 跳转控制部分（居中）
    jump_container = QWidget()
    jump_layout = QHBoxLayout(jump_container)
    jump_layout.setContentsMargins(0, 0, 0, 0)
    jump_layout.setSpacing(8)
    
    jump_label = QLabel("Go to:")
    jump_label.setStyleSheet("font-weight: 500; color: #475569; font-size: 12px;")
    jump_layout.addWidget(jump_label)
    
    parent.jump_spinbox = QSpinBox()
    parent.jump_spinbox.setMinimum(1)
    parent.jump_spinbox.setMaximum(1000)
    parent.jump_spinbox.setValue(1)
    parent.jump_spinbox.setEnabled(False)
    parent.jump_spinbox.setFixedWidth(80)
    parent.jump_spinbox.setStyleSheet("""
        QSpinBox {
            padding: 6px;
            border: 1px solid #cbd5e1;
            border-radius: 4px;
            font-size: 12px;
        }
        QSpinBox:hover {
            border-color: #94a3b8;
        }
        QSpinBox:focus {
            border: 2px solid #3b82f6;
            outline: none;
        }
        QSpinBox:disabled {
            background-color: #f8fafc;
            color: #cbd5e1;
        }
    """)
    jump_layout.addWidget(parent.jump_spinbox)
    
    parent.jump_btn = QPushButton("Jump")
    parent.jump_btn.setFixedWidth(70)
    parent.jump_btn.clicked.connect(lambda: parent.segmentation_manager.on_jump_to_image(parent.jump_spinbox.value()))
    parent.jump_btn.setEnabled(False)
    parent.jump_btn.setStyleSheet("""
        QPushButton {
            background-color: #3b82f6;
            color: white;
            border: none;
            border-radius: 4px;
            padding: 6px 12px;
            font-weight: 600;
            font-size: 12px;
        }
        QPushButton:hover {
            background-color: #2563eb;
        }
        QPushButton:pressed {
            background-color: #1d4ed8;
        }
        QPushButton:disabled {
            background-color: #93c5fd;
            color: #dbeafe;
        }
    """)
    jump_layout.addWidget(parent.jump_btn)
    
    bottom_nav_layout.addWidget(jump_container)
    
    # 添加弹性空间，让导航控件居中
    bottom_nav_layout.addStretch(1)
    
    # 下一张按钮
    parent.next_image_btn = QPushButton("Next ▶")
    parent.next_image_btn.setObjectName("nextImageBtn")
    parent.next_image_btn.setFixedWidth(100)
    parent.next_image_btn.clicked.connect(parent.segmentation_manager.on_next_image)
    parent.next_image_btn.setEnabled(False)
    bottom_nav_layout.addWidget(parent.next_image_btn)
    
    layout.addWidget(bottom_nav_container)
    
    return container
