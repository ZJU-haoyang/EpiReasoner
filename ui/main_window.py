from PyQt5.QtWidgets import QHBoxLayout, QSplitter, QSizePolicy
from ui.localized_widgets import QMainWindow, QWidget, QMessageBox, QFileDialog, QLabel, QCheckBox, QInputDialog
from PyQt5.QtCore import Qt, QTimer, QPoint, QRect
from PyQt5.QtGui import QPixmap, QPainter, QPen, QColor, QImage, QFont, QPalette, QTextCursor
import torch
import time
import gc
import matplotlib
matplotlib.use('Qt5Agg')
import numpy as np
from utils.styles import get_global_stylesheet
from core.epivision_manager import EpiVisionManager
from core.epibrain_manager import EpiBrainManager
from core.app_identity import APP_NAME, model_paths
from core.segmentation import SegmentationManager
from ui.left_panel import create_left_panel
from ui.canvas_area import create_canvas_area
from ui.right_panel import create_right_panel
from matplotlib.patches import Rectangle
import os
import sys
import io
import requests
from PIL import Image
from matplotlib.backends.backend_agg import FigureCanvasAgg
import sam3
from transformers import AutoModelForCausalLM, AutoTokenizer
from skimage.color import lab2rgb, rgb2lab
from sklearn.cluster import KMeans
from scipy.spatial.distance import cdist
from matplotlib.path import Path
from matplotlib.lines import Line2D
from skimage import measure
import matplotlib.pyplot as plt
from core.fov_manager import FOVManager
import pandas as pd
from scipy import ndimage
import cv2
import json
from core.evidence_explainer import VisualExplainer
from core.phenotype_catalog import METRIC_COLUMNS, geometry_insight_key
from matplotlib.patches import Polygon as MplPolygon
from matplotlib.patches import Circle, Ellipse
from matplotlib.figure import Figure

def generate_colors(n_colors=128, n_samples=5000):
    """在 LAB 颜色空间中使用 KMeans 生成感知均匀的颜色"""
    np.random.seed(42)
    rgb = np.random.rand(n_samples, 3)
    lab = rgb2lab(rgb.reshape(1, -1, 3)).reshape(-1, 3)
    kmeans = KMeans(n_clusters=n_colors, n_init=10, random_state=42)
    kmeans.fit(lab)
    centers_lab = kmeans.cluster_centers_
    colors_rgb = lab2rgb(centers_lab.reshape(1, -1, 3)).reshape(-1, 3)
    colors_rgb = np.clip(colors_rgb, 0, 1)
    return colors_rgb

def update_navigation_info(self):
    """更新图像导航信息"""
    if not hasattr(self, 'image_paths') or not self.image_paths:
        self.image_nav_label.setText("📸 Image: 0/0")
        if hasattr(self, 'jump_spinbox'):
            self.jump_spinbox.setEnabled(False)
            self.jump_spinbox.setMaximum(1)
            self.jump_spinbox.setValue(1)
        if hasattr(self, 'jump_btn'):
            self.jump_btn.setEnabled(False)
        return
    
    total_images = len(self.image_paths)
    current_index = self.current_image_index
    
    # 更新导航标签
    self.image_nav_label.setText(f"📸 Image: {current_index + 1}/{total_images}")
    
    # 更新跳转控件
    if hasattr(self, 'jump_spinbox'):
        self.jump_spinbox.setEnabled(True)
        self.jump_spinbox.setMaximum(total_images)
        self.jump_spinbox.setValue(current_index + 1)
    
    if hasattr(self, 'jump_btn'):
        self.jump_btn.setEnabled(True)
    
    # 更新按钮状态
    self.prev_image_btn.setEnabled(current_index > 0)
    self.next_image_btn.setEnabled(current_index < total_images - 1)

class EpiReasonerApp(QMainWindow):
    def __init__(self,language_settings=None):
        super().__init__()
        from core.i18n import language_manager
        self.language_manager=language_manager(language_settings)
        self.setWindowTitle(APP_NAME + " - Plant Epidermal Analysis")
        self.setGeometry(100, 100, 2000, 1100)
        self.processor = None
        self.state = None
        self.current_image = None
        self.current_image_array = None
        self.box_mode = "positive"
        self.drawing_box = False
        self.box_start = None
        self.current_rect = None
        self.scale_factor = 1.0  # px/μm
        self.current_prompt = ""
        self.instance_centers = []
        self.instance_areas_um2 = []
        self.instance_indices = []
        self.segmentation_masks = []
        self.segmentation_scores = []
        self.panning = False
        self.pan_start = None
        self.pan_lim_start = None
        self.current_xlim = None
        self.current_ylim = None
        self.image_nav_label = None
        self.sam3_model = None
        self.prompt_mode = "text"
        self.enable_drawing = False
        self.max_display_size = 3000
        self._last_display_size = 960
        self.llm_model = None
        self.llm_tokenizer = None
        current_file_path = os.path.abspath(__file__)
        current_dir = os.path.dirname(current_file_path)
        self.project_root = os.path.dirname(current_dir)
        vision_path, brain_path = model_paths(self.project_root)
        self.llm_model_name = str(brain_path)
        self.default_sam3_path = str(vision_path)
        self.llm_chat_history = []
        self.llm_thread = None
        self.is_llm_loading = False
        self.is_llm_generating = False
        self.last_llm_use_time = 0
        self.last_unload_ask_time = 0
        self.llm_load_time = 0
        self.auto_unload_check_interval = 600
        self.initial_unload_check_delay = 900
        self.gpu_total_memory = 0
        self.dark_mode = False
        # 初始化画布相关属性
        self.canvas = None

        self.visual_explainer = VisualExplainer(self.scale_factor)
        
        # 中间状态存储
        self.instance_boxes = []        # XYXY 绝对像素坐标格式 [x0, y0, x1, y1]
        self.instance_confidences = []  # 置信度列表
        self.instance_masks = []        # mask numpy 数组

        # 用于存储用户手动绘制的多个矩形框 (对象列表)
        self.user_drawn_patches = [] 
        # 用于存储用户绘制的矩形数据 (数据列表 [{'box': [x0,y0,x1,y1], 'mode': 'positive'}, ...])
        self.user_roi_data = []

        # metric overlay 选项到 DataFrame 列的映射
        self.metric_map = METRIC_COLUMNS
        
        # 批量分割相关变量
        self.batch_mode = False
        self.image_folder = None
        self.image_paths = []
        self.current_image_index = 0
        self.batch_results = []  # 存储批量分割结果
        self.folder_segmentation_active = False

        self.fov_manager = FOVManager(self)
        self.merged_instance_counter = 0 # 合并后实例计数器

        # 新增：主轴/短轴相关属性
        self.show_major_axis = False
        self.show_minor_axis = False
        self.instance_major_axes = []  # 存储每个实例的主轴信息 [(length, angle, start_point, end_point)]
        self.instance_minor_axes = []  # 存储每个实例的短轴信息 [(length, start_point, end_point)]
        self.major_axis_lines = []    # 画布上的主轴线对象
        self.minor_axis_lines = []    # 画布上的短轴线对象

        # 生成感知均匀的颜色表
        self.COLORS = generate_colors(n_colors=128, n_samples=5000)
        
        # 新增：标签字体大小，默认10px
        self.label_font_size = 10
        
        # 新增：比例尺校准相关变量
        self.calibrating_scale = False
        self.scale_line_start = None
        self.scale_line = None  # 用于存储绘制的线对象
        self.temp_scale_image = None  # 临时存储比例尺图像
        self.temp_scale_array = None
        
        # 新增：表型分析数据存储
        self.phenotype_data = {
            'stomata': [],      # 气孔数据
            'pavement': [],     # 表皮细胞数据
            'aperture': [],     # 孔隙数据
            'summary': {},      # 汇总统计
            'matched_pairs': [] # 匹配的气孔-孔隙对
        }
        
        # 新增：多模式分割中间结果
        self.stomata_masks = []  # 气孔掩码
        self.stomata_boxes = []
        self.stomata_confidences = []
        self.stomata_major_axes = []
        self.stomata_minor_axes = []
        self.stomata_perimeters = []  # 周长 (px)
        self.stomata_circularities = []  # 圆度
        self.stomata_feret_diameters = []  # Feret直径
        self.stomata_convexities = []  # 凸度
        
        self.pavement_masks = []  # 表皮细胞掩码
        self.pavement_boxes = []
        self.pavement_confidences = []
        self.pavement_major_axes = []
        self.pavement_minor_axes = []
        self.pavement_perimeters = []
        self.pavement_circularities = []
        self.pavement_feret_diameters = []
        self.pavement_convexities = []
        
        self.aperture_masks = []  # 孔隙面积掩码
        self.aperture_boxes = []
        self.aperture_confidences = []
        self.aperture_major_axes = []
        self.aperture_minor_axes = []
        self.aperture_perimeters = []
        self.aperture_circularities = []
        self.aperture_feret_diameters = []
        self.aperture_convexities = []
        
        # 兼容性变量：用于支持旧版本的分割结果显示
        self.instance_masks = []  # 保持向后兼容
        self.instance_boxes = []
        self.instance_confidences = []

        # 大视场多提示分析相关变量
        self.fov_multi_prompt_results = {
            'stomata': {'masks': [], 'boxes': [], 'confidences': [], 'phenotypes': pd.DataFrame()},
            'pavement': {'masks': [], 'boxes': [], 'confidences': [], 'phenotypes': pd.DataFrame()},
            'aperture': {'masks': [], 'boxes': [], 'confidences': [], 'phenotypes': pd.DataFrame()}
        }
        self.fov_current_mode = 'stomata'  # 当前显示的FOV模式
        self.fov_merged_results = None  # 合并后的结果

        if torch.cuda.is_available():
            self.gpu_total_memory = torch.cuda.get_device_properties(0).total_memory / 1024**3

        self.sam3_manager = EpiVisionManager(self)
        self.llm_manager = EpiBrainManager(self)
        self.segmentation_manager = SegmentationManager(self)

        from core.evidence_manager import EvidenceAnalysisManager
        self.evidence_manager = EvidenceAnalysisManager(self)
        from core.cleanup_manager import MaskCleanupManager
        self.cleanup_manager = MaskCleanupManager(self)
        from core.review_manager import ReviewManager
        self.review_manager = ReviewManager(self)

        self.setup_ui()
        if hasattr(self, 'model_path_input'):
             self.model_path_input.setText(self.default_sam3_path)
             
        if hasattr(self, 'llm_path_input'):
             self.llm_path_input.setText(self.llm_model_name)
        self.apply_stylesheet()

        self.status_timer = QTimer()
        self.status_timer.timeout.connect(self.update_status)
        self.status_timer.start(1000)

        self.resource_timer = QTimer()
        self.resource_timer.timeout.connect(self.check_resources)
        self.resource_timer.start(5000)

    def closeEvent(self, event):
        if self.review_manager.dialog is not None and self.review_manager.dialog.worker is not None:
            self.review_manager.dialog.worker.requestInterruption();event.ignore();return
        if not self.review_manager.shutdown():
            self.status_label.setText('Finishing project or measurement work. Please close again shortly.')
            event.ignore()
            return
        if not self.cleanup_manager.shutdown():
            self.status_label.setText('Cancelling mask cleanup. Please wait before closing.')
            event.ignore()
            return
        if not self.evidence_manager.shutdown():
            self.status_label.setText('Cancelling background analysis. Please wait before closing.')
            event.ignore()
            return
        if any(v.export_worker is not None for v in self.evidence_manager.viewers):
            self.status_label.setText('Export in progress. Please wait before closing.')
            event.ignore()
            return
        if self.review_manager.dirty:
            choice=QMessageBox.question(self,'Unsaved Project','Save review changes before closing?',QMessageBox.Save|QMessageBox.Discard|QMessageBox.Cancel,QMessageBox.Save)
            if choice==QMessageBox.Save:
                self.review_manager.close_after_save=True;self.review_manager.save()
                if self.review_manager.worker is None:self.review_manager.close_after_save=False
                event.ignore();return
            if choice!=QMessageBox.Discard:event.ignore();return
        super().closeEvent(event)

    def setup_ui(self):
        from ui.localized_widgets import QMenuBar,QPushButton
        self.setMenuBar(QMenuBar(self))
        self.language_button=QPushButton('中文 / English',self)
        self.language_button.setObjectName('languageSwitchButton')
        self.language_button.setToolTip('Switch interface language')
        self.language_button.setMinimumWidth(128)
        self.language_button.clicked.connect(lambda:self.language_manager.toggle())
        self.menuBar().setCornerWidget(self.language_button,Qt.TopRightCorner)
        file_menu=self.menuBar().addMenu('Project')
        for title,shortcut,action in [('Open Project…','Ctrl+O',self.review_manager.load),('Save Project','Ctrl+S',self.review_manager.save),('Save Project As…','Ctrl+Shift+S',lambda:self.review_manager.save(True))]:
            item=file_menu.addAction(title);item.setShortcut(shortcut);item.triggered.connect(lambda checked=False,fn=action:fn())
        file_menu.addAction('Recover Autosave…',self.review_manager.recover)
        tools=self.menuBar().addMenu('Review')
        tools.addAction('Review Workspace',self.review_manager.open)
        from ui.review_workspace import MethodsDialog
        tools.addAction('Measurement Definitions',lambda:MethodsDialog(self).exec_())
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)
        main_layout.setSpacing(0)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_splitter = QSplitter(Qt.Horizontal)
        main_splitter.setHandleWidth(2)
        main_splitter.setStyleSheet("QSplitter::handle { background-color: #dbe9f7; } QSplitter::handle:hover { background-color: #bfdbfe; }")
        left_panel = create_left_panel(self)
        canvas_container = create_canvas_area(self)
        right_panel = create_right_panel(self)
        main_splitter.addWidget(left_panel)
        main_splitter.addWidget(canvas_container)
        main_splitter.addWidget(right_panel)
        main_splitter.setStretchFactor(0, 0)
        main_splitter.setStretchFactor(1, 2)
        main_splitter.setStretchFactor(2, 3)
        main_splitter.setSizes([380, 800, 500])
        main_layout.addWidget(main_splitter)

        # === 设置默认实例标签显示模式为"Hide Labels" ===
        # 选项顺序：0=Show Index, 1=Show Index and Area, 2=Hide Labels
        self.show_labels_combo.setCurrentIndex(2)
        self.update_display()

        # 设置标签字体大小滚轮的初始值和连接信号
        self.font_size_slider.setValue(self.label_font_size)
        self.font_size_slider.valueChanged.connect(self.on_label_size_change)

        if hasattr(self, 'metric_vis_combo'):
            # 当选择改变时，更新画布显示
            self.metric_vis_combo.currentIndexChanged.connect(self.update_display) 
            # 当选择改变时，更新左下角的文字解释 [关键修改]
            self.metric_vis_combo.currentIndexChanged.connect(self.update_metric_insight_text)

        # 2. 监听"Scientific Validation"下拉菜单
        if hasattr(self, 'explain_metric_combo'):
            self.explain_metric_combo.currentIndexChanged.connect(self.update_display)
            # 当选择改变时，更新左下角的文字解释 [关键修改]
            self.explain_metric_combo.currentIndexChanged.connect(self.update_metric_insight_text)

        # 3. 初始化文字显示
        self.update_metric_insight_text()

        if hasattr(self, 'prev_tile_btn'):
            self.prev_tile_btn.setEnabled(False)
        if hasattr(self, 'next_tile_btn'):
            self.next_tile_btn.setEnabled(False)
        if hasattr(self, 'merge_results_btn'):
            self.merge_results_btn.setEnabled(False)
        if hasattr(self, 'process_tiles_btn'):
            self.process_tiles_btn.setEnabled(True)
            
        # 连接表型分析相关的控件信号
        if hasattr(self, 'confidence_threshold_slider'):
            self.confidence_threshold_slider.valueChanged.connect(self.on_confidence_threshold_changed)
        if hasattr(self, 'scale_factor_input'):
            self.scale_factor_input.valueChanged.connect(self.on_scale_factor_changed)

        # 连接FOV显示按钮（如果按钮在其他地方创建）
        if hasattr(self, 'show_fov_stomata_btn'):
            self.show_fov_stomata_btn.clicked.connect(
                lambda: self.display_fov_multi_prompt_results('stomata')
            )
        
        if hasattr(self, 'show_fov_pavement_btn'):
            self.show_fov_pavement_btn.clicked.connect(
                lambda: self.display_fov_multi_prompt_results('pavement')
            )
        
        if hasattr(self, 'show_fov_aperture_btn'):
            self.show_fov_aperture_btn.clicked.connect(
                lambda: self.display_fov_multi_prompt_results('aperture')
            )
        
        # 连接FOV多提示分析相关按钮状态
        if hasattr(self, 'process_fov_multi_btn'):
            self.process_fov_multi_btn.setEnabled(False)
            self.merge_fov_multi_btn.setEnabled(False)
            self.show_fov_stomata_btn.setEnabled(False)
            self.show_fov_pavement_btn.setEnabled(False)
            self.show_fov_aperture_btn.setEnabled(False)
            self.export_fov_comprehensive_btn.setEnabled(False)

        from PyQt5.QtCore import QTimer
        QTimer.singleShot(100, self.update_fov_multi_prompt_status)
        # 初始状态更新
        self.update_fov_multi_prompt_status()

    def on_calibrate_scale(self):
        """激活从图像校准比例尺的模式"""
        if self.current_image_array is None:
            QMessageBox.warning(self, "Warning", "Please load an image first.")
            return

        self.calibrating_scale = True
        # 禁用其他可能冲突的模式
        self.drawing_box = False 
        self.panning = False
        if hasattr(self, 'enable_drawing_checkbox'):
            self.enable_drawing_checkbox.setChecked(False)
        
        self.status_label.setText("📏 Calibration Mode: Click and drag to draw a line of known length.")
        # 改变光标提示用户
        self.setCursor(Qt.CrossCursor)

    def apply_stylesheet(self):
        from utils.theme import ThemeController
        if not hasattr(self, 'theme_controller'):
            self.theme_controller = ThemeController(self)
        self.theme_controller.apply(self.dark_mode)

    def toggle_dark_mode(self, state):
        self.dark_mode = (state == Qt.Checked)
        self.apply_stylesheet()
        bg_color = '#1f2937' if self.dark_mode else '#f5f7fa'

        self.canvas.figure.patch.set_facecolor(bg_color)
        for axes in self.canvas.figure.axes:
            axes.set_facecolor(bg_color)
        self.update_display()
        self.canvas.draw_idle()

    def update_status(self):
        """
        周期性更新系统状态、资源占用显示以及模型状态指示器的样式。
        """
        # ==================== 定义状态样式 ====================
        # 样式 1: 未加载 (Amber/Yellow) - 保持原有警示风格
        style_unloaded = """
            QLabel {
                font-size: 13px;
                color: #b45309; /* Dark Amber text */
                padding: 8px 12px;
                background-color: #fefce8; /* Light Yellow bg */
                border-left: 4px solid #f59e0b; /* Amber accent */
                border-radius: 6px;
                font-weight: 600;
            }
        """
        
        # 样式 2: 已加载 (Emerald/Green) - 科学 UI 成功状态
        style_loaded = """
            QLabel {
                font-size: 13px;
                color: #065f46; /* Dark Emerald text */
                padding: 8px 12px;
                background-color: #ecfdf5; /* Light Emerald bg */
                border-left: 4px solid #10b981; /* Emerald accent */
                border-radius: 6px;
                font-weight: 600;
            }
        """

        # ==================== 更新 SAM3 模型状态 (Left Panel) ====================
        status_parts = []
        
        # 检查 SAM3 是否加载
        is_sam_loaded = self.sam3_manager.processor is not None
        
        if hasattr(self, 'sam_status_label'):
            if is_sam_loaded:
                self.sam_status_label.setText("✅ EpiVision Status: Model Loaded and Ready")
                self.sam_status_label.setStyleSheet(style_loaded)
            else:
                self.sam_status_label.setText("🟡 EpiVision Status: Model Not Loaded")
                self.sam_status_label.setStyleSheet(style_unloaded)

        if not is_sam_loaded:
            status_parts.append("🔄 EpiVision: Not Loaded")
        else:
            status_parts.append("✅ EpiVision: Loaded")

        # ==================== 更新 LLM 模型状态 (Right Panel) ====================
        # 检查 LLM 是否加载
        is_llm_loaded = self.llm_manager.llm_model is not None
        
        if hasattr(self, 'llm_status_label'):
            if is_llm_loaded:
                # 检查是否正在生成中，微调显示的文本
                if self.llm_manager.is_llm_generating:
                    self.llm_status_label.setText("🤔 Status: AI Generating Response...")
                    # 生成时也可以保持绿色，或者定义一个蓝色样式，这里暂时保持绿色表示'在线'
                    self.llm_status_label.setStyleSheet(style_loaded)
                else:
                    self.llm_status_label.setText("✅ Status: EpiBrain Active & Ready")
                    self.llm_status_label.setStyleSheet(style_loaded)
            else:
                self.llm_status_label.setText("🟡 Status: Model Not Loaded")
                self.llm_status_label.setStyleSheet(style_unloaded)

        if not is_llm_loaded:
            status_parts.append("💭 EpiBrain: Not Loaded")
        else:
            status_parts.append("🤖 EpiBrain: Loaded")
            if self.llm_manager.is_llm_generating:
                status_parts.append("(Generating...)")

        # ==================== 更新系统资源状态 (Global Status) ====================
        if torch.cuda.is_available():
            allocated = torch.cuda.memory_allocated() / 1024**3
            if self.gpu_total_memory > 0:
                status_parts.append(f"🎮 GPU: {allocated:.2f}/{self.gpu_total_memory:.2f} GB")
            else:
                status_parts.append(f"🎮 GPU: {allocated:.2f} GB allocated")
        
        # 添加表型分析状态
        if self.phenotype_data.get('summary'):
            stomata_count = len(self.phenotype_data.get('stomata', []))
            pavement_count = len(self.phenotype_data.get('pavement', []))
            status_parts.append(f"📊 Phenotype: {stomata_count}S/{pavement_count}P")
            
        # 添加FOV多提示分析状态
        if any(len(self.fov_multi_prompt_results[mode]['masks']) > 0 for mode in ['stomata', 'pavement', 'aperture']):
            status_parts.append("🌍 FOV Multi-Analysis: Ready")
            
        # 更新顶部全局状态栏文本
        if hasattr(self, 'status_label'):
             self.status_label.setText(" | ".join(status_parts))

    def check_resources(self):
        current_time = time.time()
        if self.llm_manager.llm_model is not None and not self.llm_manager.is_llm_generating:
            idle_time = current_time - max(self.llm_manager.last_llm_use_time, self.llm_manager.llm_load_time)
            should_check = False
            if self.llm_manager.llm_load_time > 0 and idle_time >= self.llm_manager.initial_unload_check_delay:
                if self.llm_manager.last_unload_ask_time == 0:
                    should_check = True
            elif self.llm_manager.last_unload_ask_time > 0:
                time_since_last_ask = current_time - self.llm_manager.last_unload_ask_time
                if time_since_last_ask >= self.llm_manager.auto_unload_check_interval:
                    should_check = True
            if should_check:
                if torch.cuda.is_available():
                    allocated = torch.cuda.memory_allocated() / 1024**3
                    if allocated > 4.0:
                        self.ask_unload_llm()

    def ask_unload_llm(self):
        self.llm_manager.last_unload_ask_time = time.time()
        reply = QMessageBox.question(
            self, "Auto Resource Management",
            "EpiBrain has been idle for a while and is using significant GPU memory. "
            "Would you like to unload it to free resources?\n\n"
            "(I'll ask again in 10 minutes if you say no)",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            self.llm_manager.on_unload_llm()

    def on_browse_model(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Select EpiVision Model Checkpoint", 
            "", "Checkpoint Files (*.pth *.pt *.bin);;All Files (*.*)"
        )
        if file_path:
            self.model_path_input.setText(file_path)

    def on_load_model(self):
        checkpoint_path = self.model_path_input.text().strip() or None
        self.sam3_manager.init_sam3_model(checkpoint_path)
        # 更新FOV多提示分析状态
        self.update_fov_multi_prompt_status()

    def on_prompt_mode_change(self):
        """处理提示模式切换"""
        if self.text_mode_radio.isChecked():
            # 文本提示模式
            self.text_prompt_group.setVisible(True)
            self.box_prompt_group.setVisible(False)
            
            # 关键：禁用框选模式
            self.enable_drawing = False
            if hasattr(self.canvas, 'box_drawing_mode'):
                self.canvas.box_drawing_mode = False
                
        elif self.box_mode_radio.isChecked():
            # 框选提示模式
            self.text_prompt_group.setVisible(False)
            self.box_prompt_group.setVisible(True)

    def on_enable_drawing_change(self, state):
        """处理框选工具启用/禁用状态变化"""
        enabled = (state == Qt.Checked)
        self.enable_drawing = enabled
        
        # 更新画布的框选模式
        if hasattr(self.canvas, 'box_drawing_mode'):
            self.canvas.box_drawing_mode = enabled
        
        # 如果禁用框选工具，清除所有已绘制的矩形
        if not enabled:
            # 清除正在画的（如果有）
            if self.current_rect is not None:
                try:
                    self.current_rect.remove()
                except:
                    pass
                self.current_rect = None
            
            # 清除已经画好的列表
            for patch in self.user_drawn_patches:
                try:
                    patch.remove()
                except:
                    pass
            self.user_drawn_patches = []
            self.user_roi_data = []
            self.canvas.draw_idle()
        
        # 确保当前提示模式是Box模式
        if not hasattr(self, 'box_mode_radio') or not self.box_mode_radio.isChecked():
            if enabled:
                self.enable_drawing_checkbox.setChecked(False)
                self.enable_drawing = False
                if hasattr(self.canvas, 'box_drawing_mode'):
                    self.canvas.box_drawing_mode = False
                QMessageBox.warning(self, "Warning", "Please switch to Box Prompt mode first")
                return
        
        if enabled:
            self.status_label.setText("🟢 Box drawing enabled. Click and drag on the image to draw a box.")
        else:
            self.status_label.setText("🔵 Box drawing disabled.")
            
        # 强制重绘画布
        self.canvas.update()

    def on_box_mode_change(self, checked):
        """处理框选模式变化（包含/排除）"""
        if hasattr(self, 'positive_radio'):
            if self.positive_radio.isChecked():
                self.box_mode = "positive"
            else:
                self.box_mode = "negative"
            
            # 更新状态
            mode_str = "positive" if self.box_mode == "positive" else "negative"
            self.status_label.setText(f"📦 Box mode set to: {mode_str}")

    def on_size_change(self, value):
        self.size_label.setText(f"Zoom: {value/960:.0%}")
        previous = self._last_display_size
        self._last_display_size = value
        if self.current_image is not None:
            xlim, ylim = self.canvas.ax.get_xlim(), self.canvas.ax.get_ylim()
            self.resize_figure()
            self.update_display()
            factor = previous / value
            cx, cy = sum(xlim)/2, sum(ylim)/2
            self.canvas.ax.set_xlim([cx+(x-cx)*factor for x in xlim])
            self.canvas.ax.set_ylim([cy+(y-cy)*factor for y in ylim])
            self.canvas.draw_idle()

    def resize_figure(self):
        if self.current_image is None:
            return
        # Qt owns the viewport dimensions. A fixed image-sized Figure otherwise
        # paints a mismatched renderer into the top-left of the canvas widget.
        ratio = self.canvas.device_pixel_ratio
        dpi = self.canvas.figure.dpi
        self.canvas.figure.set_size_inches(self.canvas.width()*ratio/dpi,
                                            self.canvas.height()*ratio/dpi, forward=False)
        self.canvas.ax.set_anchor('C')
        self.canvas.draw()

    def update_display(self):
        if self.calibrating_scale:
            # 在校准模式下，显示临时比例尺图像
            if self.temp_scale_array is not None:
                self.canvas.ax.cla()
                self.canvas.ax.imshow(self.temp_scale_array)
                self.canvas.ax.axis('off')
                self.canvas.draw_idle()
            return
        
        if self.current_image_array is None:
            return
        
        # 清空画布
        self.canvas.ax.cla()
        self.canvas.ax.imshow(self.current_image_array)
        self.canvas.ax.set_anchor('C')

        explain_mode = "None"
        if hasattr(self, 'explain_metric_combo'):
            explain_mode = self.explain_metric_combo.sourceCurrentText()

        self.canvas.ax.axis('off')
        
        # 清空之前的标注和框
        self.canvas.instance_annotations = []
        self.canvas.instance_boxes_patches = []
        
        # 清空之前的轴线
        self.clear_axis_lines()
        
        # 检查是否有任何分割结果（包括多模式和单模式）
        has_any_results = False
        
        # 检查多模式结果
        has_multi_mode_results = (len(self.stomata_masks) > 0 or 
                                 len(self.pavement_masks) > 0 or 
                                 len(self.aperture_masks) > 0)
        
        # 检查单模式结果（向后兼容）
        has_single_mode_results = len(self.instance_masks) > 0
        
        if not has_multi_mode_results and not has_single_mode_results:
            # 没有结果，直接显示图像
            self.canvas.draw_idle()
            self.status_label.setText("📸 Image loaded - Ready for segmentation")
            return
        
        # 确定置信度阈值
        confidence_threshold = 0.5  # 默认值
        if hasattr(self, 'confidence_threshold_slider'):
            confidence_threshold = self.confidence_threshold_slider.value() / 100.0
        elif hasattr(self, 'confidence_slider'):
            confidence_threshold = self.confidence_slider.value() / 100.0
        
        img_h, img_w = self.current_image_array.shape[:2]
        mask_overlay = np.zeros((img_h, img_w, 4), dtype=np.float32)
        total_visible_count = 0
        
        # 处理多模式分割结果
        if has_multi_mode_results:
            # 显示气孔（使用颜色组 0-42）
            stomata_count = self._display_masks(self.stomata_masks, self.stomata_confidences, 
                                               self.stomata_boxes, mask_overlay, 
                                               confidence_threshold, color_start=0, mode='stomata')
            
            # 显示表皮细胞（颜色组 43-85）
            pavement_count = self._display_masks(self.pavement_masks, self.pavement_confidences, 
                                                self.pavement_boxes, mask_overlay, 
                                                confidence_threshold, color_start=43, mode='pavement')
            
            # 显示孔隙（颜色组 86-128）
            aperture_count = self._display_masks(self.aperture_masks, self.aperture_confidences, 
                                                self.aperture_boxes, mask_overlay, 
                                                confidence_threshold, color_start=86, mode='aperture')
            
            total_visible_count = stomata_count + pavement_count + aperture_count
            
            # 绘制轴线（为每个模式分别绘制）
            self._draw_axes(self.stomata_masks, self.stomata_major_axes, 
                           self.stomata_minor_axes, 'stomata')
            self._draw_axes(self.pavement_masks, self.pavement_major_axes, 
                           self.pavement_minor_axes, 'pavement')
            self._draw_axes(self.aperture_masks, self.aperture_major_axes, 
                           self.aperture_minor_axes, 'aperture')
            
            # ======== 为多模式结果添加实例标签 ========
            if hasattr(self, 'show_labels_combo'):
                label_mode = self.show_labels_combo.currentIndex()
                if label_mode != 2:  # 非隐藏标签模式
                    # 为气孔添加标签
                    self._add_labels_for_mode(self.stomata_masks, self.stomata_boxes, 
                                            self.stomata_confidences, self.stomata_major_axes,
                                            self.stomata_minor_axes, color_start=0, 
                                            label_prefix='S', label_mode=label_mode,
                                            confidence_threshold=confidence_threshold)
                    
                    # 为表皮细胞添加标签
                    self._add_labels_for_mode(self.pavement_masks, self.pavement_boxes,
                                            self.pavement_confidences, self.pavement_major_axes,
                                            self.pavement_minor_axes, color_start=43,
                                            label_prefix='P', label_mode=label_mode,
                                            confidence_threshold=confidence_threshold)
                    
                    # 为孔隙添加标签
                    self._add_labels_for_mode(self.aperture_masks, self.aperture_boxes,
                                            self.aperture_confidences, self.aperture_major_axes,
                                            self.aperture_minor_axes, color_start=86,
                                            label_prefix='A', label_mode=label_mode,
                                            confidence_threshold=confidence_threshold)
        
        # 处理单模式分割结果（向后兼容）
        elif has_single_mode_results:
            total_visible_count = self._display_single_mode_masks(mask_overlay, confidence_threshold)
            
            # ======== 为单模式结果添加实例标签 ========
            if hasattr(self, 'show_labels_combo'):
                label_mode = self.show_labels_combo.currentIndex()
                if label_mode != 2:  # 非隐藏标签模式
                    self._add_labels_for_single_mode(label_mode, confidence_threshold)
        
        # 叠加掩码到图像
        if total_visible_count > 0:
            self.canvas.ax.imshow(mask_overlay, alpha=mask_overlay[..., 3])
            self.status_label.setText(f"✅ Found {total_visible_count} instances (threshold ≥ {confidence_threshold:.2f})")
        else:
            self.status_label.setText(f"⚠️ No objects above confidence threshold ({confidence_threshold:.2f})")

        # === 绘制科学解释层 ===    
        if explain_mode != "None":
            # 多模式结果
            for i, mask_np in enumerate(self.instance_masks):
                # 过滤置信度
                if self.instance_confidences[i] < confidence_threshold: continue
                
                # 调用解释绘图
                self.draw_metric_explanation(mask_np, self.canvas.ax, explain_mode)
                
        self.canvas.draw_idle()

    def save_visualization_to_file(self, file_path):
        """
        保存当前可视化状态到文件，确保与界面显示完全一致 (包含 Scientific Validation)。
        使用 Agg 后端进行离屏渲染，不影响 UI 响应。
        """
        if self.current_image_array is None:
            return

        # 1. 创建一个临时的 Figure (离屏)
        h, w = self.current_image_array.shape[:2]
        dpi = 100
        # 保持原图比例
        fig = Figure(figsize=(w/dpi, h/dpi), dpi=dpi)
        canvas = FigureCanvasAgg(fig)
        ax = fig.add_subplot(111)
        
        # 2. 绘制基础图像
        ax.imshow(self.current_image_array)
        ax.axis('off')
        
        # 3. 获取当前界面的可视化配置参数
        confidence_threshold = 0.5
        if hasattr(self, 'confidence_threshold_slider'):
            confidence_threshold = self.confidence_threshold_slider.value() / 100.0
        elif hasattr(self, 'confidence_slider'):
            confidence_threshold = self.confidence_slider.value() / 100.0

        label_mode = 2 # Default: Hide Labels
        if hasattr(self, 'show_labels_combo'):
            label_mode = self.show_labels_combo.currentIndex()

        show_boxes = False
        if hasattr(self, 'show_boxes_checkbox'):
            show_boxes = self.show_boxes_checkbox.isChecked()
            
        explain_mode = "None"
        if hasattr(self, 'explain_metric_combo'):
            explain_mode = self.explain_metric_combo.sourceCurrentText()

        # 4. 准备绘图数据
        # 检查是否为多模式结果
        has_multi = (len(self.stomata_masks) > 0 or len(self.pavement_masks) > 0 or len(self.aperture_masks) > 0)
        
        mask_overlay = np.zeros((h, w, 4), dtype=np.float32)
        
        # 定义内部辅助绘图函数 (逻辑复用自 update_display)
        def draw_layer(masks, confidences, boxes, axes_major, axes_minor, color_start, prefix, data_source=None):
            for i, mask_np in enumerate(masks):
                if i >= len(confidences): break
                score = confidences[i]
                if score < confidence_threshold: continue
                
                # Mask
                binary_mask = mask_np > 0.5
                if not np.any(binary_mask): continue

                color = self.COLORS[(color_start + i) % len(self.COLORS)]
                mask_overlay[binary_mask, :3] = color
                mask_overlay[binary_mask, 3] = 0.5
                
                # Box
                if show_boxes and i < len(boxes):
                    box = boxes[i]
                    if len(box) >= 4:
                        # 确保坐标格式正确 (x0, y0, w, h)
                        x0, y0, x1, y1 = box[:4]
                        rect = Rectangle((x0, y0), x1-x0, y1-y0, 
                                         edgecolor=color, facecolor='none', lw=2, linestyle='--')
                        ax.add_patch(rect)
                
                # Label & Metric Overlay
                if label_mode != 2:
                    cx, cy = self._calculate_center(binary_mask, boxes[i] if i < len(boxes) else None)
                    txt = f"{prefix}#{i+1}"
                    
                    if label_mode == 1: # Index & Area
                        area = np.sum(binary_mask) / (self.scale_factor**2)
                        txt += f"\n{area:.1f}"
                    
                    # 添加 Metric Overlay
                    if hasattr(self, 'metric_vis_combo'):
                        selected_metric = self.metric_vis_combo.sourceCurrentText()
                        if selected_metric != "None" and data_source is not None:
                            # 尝试从预计算的 data_source 中获取数据
                            metric_key = self.metric_map.get(selected_metric)
                            if metric_key:
                                item_data = self._metric_row(data_source,i+1)
                                # 兼容 dict 或 DataFrame row
                                val = item_data.get(metric_key) if isinstance(item_data, dict) else getattr(item_data, metric_key, None)
                                if val is not None and not pd.isna(val):
                                    if metric_key in ["lobe_count"]:
                                        val_str = f"{int(val)}"
                                    elif metric_key in ["perimeter_um", "feret_diameter_um"]:
                                        val_str = f"{val:.1f}μm"
                                    else:
                                        val_str = f"{val:.2f}"
                                    txt += f"\n{selected_metric.split()[0]}:{val_str}"

                    ax.text(cx, cy, txt, color='white', fontsize=self.label_font_size, 
                            ha='center', va='center', fontweight='bold',
                            bbox=dict(boxstyle='round,pad=0.2', facecolor=color, alpha=0.8))

                # Scientific Validation Overlay (调用主窗口现有的绘图逻辑)
                if explain_mode != "None":
                    self.draw_metric_explanation(mask_np, ax, explain_mode)

                # Axes
                if self.show_major_axis and i < len(axes_major) and axes_major[i]:
                    l, p1, p2 = axes_major[i]
                    ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color='#FFD700', lw=1.5)
                if self.show_minor_axis and i < len(axes_minor) and axes_minor[i]:
                    l, p1, p2 = axes_minor[i]
                    ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color='#00FFFF', lw=1.5)

        # 执行绘图
        if has_multi:
            # 气孔
            draw_layer(self.stomata_masks, self.stomata_confidences, self.stomata_boxes, 
                       self.stomata_major_axes, self.stomata_minor_axes, 0, 'S',
                       self.phenotype_data.get('stomata', []))
            # 表皮细胞
            draw_layer(self.pavement_masks, self.pavement_confidences, self.pavement_boxes, 
                       self.pavement_major_axes, self.pavement_minor_axes, 43, 'P',
                       self.phenotype_data.get('pavement', []))
            # 气孔孔径
            draw_layer(self.aperture_masks, self.aperture_confidences, self.aperture_boxes, 
                       self.aperture_major_axes, self.aperture_minor_axes, 86, 'A',
                       self.phenotype_data.get('aperture', []))
        else:
            # 单模式兼容
            # 尝试获取当前的单模式数据源 (可能是 stomata 列表，也可能是通用列表)
            # 这里简单起见使用通用逻辑，若有单模式的 DataFrame 可传入
            draw_layer(self.instance_masks, self.instance_confidences, self.instance_boxes, 
                       self.instance_major_axes, self.instance_minor_axes, 0, '')

        # 叠加 Mask 层
        ax.imshow(mask_overlay, alpha=mask_overlay[..., 3])
        
        # 5. 保存并关闭
        fig.savefig(file_path, bbox_inches='tight', pad_inches=0, dpi=dpi)
        plt.close(fig)

    def _display_masks(self, masks, confidences, boxes, overlay, threshold, color_start=0, mode='stomata'):
        """显示特定模式的掩码"""
        visible_count = 0
        
        for i, mask_np in enumerate(masks):
            score = confidences[i] if i < len(confidences) else 0.0
            if score < threshold:
                continue
            
            if not np.any(mask_np > 0.5):continue
            visible_count += 1
            
            color_idx = (color_start + i) % len(self.COLORS)
            color_rgb = self.COLORS[color_idx]  # [0-1] RGB
            
            binary_mask = mask_np > 0.5
            overlay[binary_mask, :3] = color_rgb
            overlay[binary_mask, 3] = 0.5  # 半透明
            
            # 显示锚框（仅当复选框选中时）
            if hasattr(self, 'show_boxes_checkbox') and self.show_boxes_checkbox.isChecked() and i < len(boxes):
                box = boxes[i]
                if len(box) >= 4:
                    x0, y0, x1, y1 = box
                    w = x1 - x0
                    h = y1 - y0
                    rect = Rectangle(
                        (x0, y0), w, h,
                        edgecolor=color_rgb,
                        facecolor='none',
                        linewidth=1.8,
                        linestyle='--'
                    )
                    self.canvas.ax.add_patch(rect)
                    self.canvas.instance_boxes_patches.append(rect)
        
        return visible_count

    def _display_single_mode_masks(self, overlay, threshold):
        """显示单模式掩码（向后兼容）"""
        visible_count = 0
        
        for i, mask_np in enumerate(self.instance_masks):
            score = self.instance_confidences[i] if i < len(self.instance_confidences) else 0.0
            if score < threshold:
                continue
            
            if not np.any(mask_np > 0.5):continue
            visible_count += 1
            
            color_idx = i % len(self.COLORS)
            color_rgb = self.COLORS[color_idx]  # [0-1] RGB
            
            binary_mask = mask_np > 0.5
            overlay[binary_mask, :3] = color_rgb
            overlay[binary_mask, 3] = 0.5  # 半透明
            
            # 显示锚框（仅当复选框选中时）
            if hasattr(self, 'show_boxes_checkbox') and self.show_boxes_checkbox.isChecked() and i < len(self.instance_boxes):
                box = self.instance_boxes[i]
                if len(box) >= 4:
                    x0, y0, x1, y1 = box
                    w = x1 - x0
                    h = y1 - y0
                    rect = Rectangle(
                        (x0, y0), w, h,
                        edgecolor=color_rgb,
                        facecolor='none',
                        linewidth=1.8,
                        linestyle='--'
                    )
                    self.canvas.ax.add_patch(rect)
                    self.canvas.instance_boxes_patches.append(rect)
        
        return visible_count

    def _draw_axes(self, masks, major_axes, minor_axes, mode):
        """绘制特定模式的轴线"""
        if not masks:
            return
        
        # 确保数据列表长度足够
        if len(major_axes) < len(masks) or len(minor_axes) < len(masks):
             # 如果数据不同步，尝试即时重新计算
             self.recalculate_all_axes()

        for i, mask_np in enumerate(masks):
            binary_mask = mask_np > 0.5
            if binary_mask.any():
                # 绘制主轴 (增加 zorder 确保显示在顶层)
                if self.show_major_axis and i < len(major_axes) and major_axes[i] is not None:
                    try:
                        length, start, end = major_axes[i]
                        line = self.canvas.ax.plot([start[0], end[0]], [start[1], end[1]], 
                                                   color='#FFD700', linewidth=2, linestyle='-', zorder=10)[0] # Gold color
                        self.major_axis_lines.append(line)
                    except Exception as e:
                        print(f"Error drawing major axis for {mode} instance {i}: {e}")
                
                # 绘制短轴 (增加 zorder 确保显示在顶层)
                if self.show_minor_axis and i < len(minor_axes) and minor_axes[i] is not None:
                    try:
                        length, start, end = minor_axes[i]
                        line = self.canvas.ax.plot([start[0], end[0]], [start[1], end[1]], 
                                                   color='#00FFFF', linewidth=2, linestyle='-', zorder=10)[0] # Cyan color
                        self.minor_axis_lines.append(line)
                    except Exception as e:
                        print(f"Error drawing minor axis for {mode} instance {i}: {e}")

    def _add_labels_for_mode(self, masks, boxes, confidences, major_axes, minor_axes, 
                           color_start=0, label_prefix='', label_mode=0, confidence_threshold=0.5):
        """为特定模式添加实例标签"""
        selected_metric_text = "None"
        if hasattr(self, 'metric_vis_combo'):
            selected_metric_text = self.metric_vis_combo.sourceCurrentText()
            
        metric_key_map = METRIC_COLUMNS
        
        target_metric_key = metric_key_map.get(selected_metric_text)
        
        # 确定当前是在处理哪种模式的数据
        # 这里的 phenotype_data 已经在 segmentation.py 中被正确填充了
        current_data_list = []
        if label_prefix == 'S': # Stomata
            current_data_list = self.phenotype_data.get('stomata', [])
        elif label_prefix == 'P': # Pavement
            current_data_list = self.phenotype_data.get('pavement', [])
        elif label_prefix == 'A': # Aperture
            current_data_list = self.phenotype_data.get('aperture', [])

        for i, mask_np in enumerate(masks):
            # 索引检查
            if i >= len(confidences): break

            score = confidences[i]
            if score < confidence_threshold:
                continue
            
            binary_mask = mask_np > 0.5
            if not binary_mask.any():
                continue
            
            color_idx = (color_start + i) % len(self.COLORS)
            color_rgb = self.COLORS[color_idx]
            
            # 计算中心点
            center_x, center_y = self._calculate_center(binary_mask, boxes[i] if i < len(boxes) else None)
            
            # 获取面积
            area_px = np.sum(binary_mask)
            area_um2 = area_px / (self.scale_factor ** 2)
            
            # 如果已有计算好的数据，优先使用 (增强稳定性)
            if current_data_list:
                 data_item = self._metric_row(current_data_list,i+1)
                 if isinstance(data_item, dict) and 'area_um2' in data_item:
                     area_um2 = data_item['area_um2']
            from core.analysis_policy import eligible
            if not eligible(mask_np,getattr(masks,'context',None),i+1)[0]:area_um2=float('nan')

            # === 构建基础标签 ===
            label_text = self._build_label_text(
                i, label_prefix, label_mode, score, 
                major_axes[i] if i < len(major_axes) else None,
                minor_axes[i] if i < len(minor_axes) else None,
                area_um2=area_um2 
            )
            
            # === 追加 Metric Overlay ===
            # 只有当选择了有效指标且数据列表中有对应项时才显示
            if target_metric_key and current_data_list:
                data_item = self._metric_row(current_data_list,i+1)
                if isinstance(data_item, dict) and target_metric_key in data_item:
                    val = data_item[target_metric_key]
                    
                    if val is not None and not pd.isna(val):
                        if isinstance(val, float):
                            if target_metric_key in ["perimeter_um", "feret_diameter_um"]:
                                val_str = f"{val:.1f}μm"
                            elif target_metric_key in ["lobe_count", "lobe_count_vg", "neck_count_vg"]:
                                val_str = f"{int(val)}"
                            else:
                                val_str = f"{val:.2f}"
                        else:
                            val_str = str(val)
                            
                        short_name = selected_metric_text.split(' ')[0][:4] 
                        label_text += f"\n{short_name}:{val_str}"

            # 添加标签
            annotation = self.canvas.ax.text(
                center_x, center_y, label_text,
                color='white',
                fontsize=self.label_font_size,
                fontweight='bold',
                ha='center',
                va='center',
                bbox=dict(boxstyle='round,pad=0.4', facecolor=color_rgb, alpha=0.8)
            )
            self.canvas.instance_annotations.append(annotation)

    def update_metric_insight_text(self):
        """
        根据当前选择的指标，更新左侧面板的生物学/科学见解文本。
        优先级：Scientific Validation (Visual Explainer) > Metric Overlay
        """
        if not hasattr(self, 'metric_explanation_label'):
            return

        insight_text = ""
        selected_metric = "None"
        
        # 1. 检查 Visual Explainer (优先级高，因为它是专门用来解释的)
        if hasattr(self, 'explain_metric_combo'):
            explainer_text = self.explain_metric_combo.sourceCurrentText()
            if explainer_text != "None":
                selected_metric = explainer_text

        # 2. 如果 Explainer 是 None，检查 Metric Overlay
        if selected_metric == "None" and hasattr(self, 'metric_vis_combo'):
            overlay_text = self.metric_vis_combo.sourceCurrentText()
            if overlay_text != "None":
                selected_metric = overlay_text

        # 3. 获取见解文本
        if selected_metric != "None":
            # 直接调用 VisualExplainer 的逻辑获取文本，无需绘图
            insight_text = self.visual_explainer._get_insight(geometry_insight_key(selected_metric))
        else:
            # 默认提示
            insight_text = "💡 Select Metric Labels or a Geometry Overlay in the phenotype panel to view its interpretation."

        self.metric_explanation_label.setText(insight_text)

    def _add_labels_for_single_mode(self, label_mode, confidence_threshold):
        """
        为单模式结果添加实例标签 
        """
        # 1. 获取数据源：从 SegmentationManager 获取计算好的 DataFrame
        df = None
        if hasattr(self, 'segmentation_manager') and hasattr(self.segmentation_manager, 'current_phenotype_df'):
            df = self.segmentation_manager.current_phenotype_df
        
        # 2. 获取用户在左侧面板选择的可视化指标
        selected_metric_text = "None"
        if hasattr(self, 'metric_vis_combo'):
            selected_metric_text = self.metric_vis_combo.sourceCurrentText()
            
        # 3. 建立映射：UI 显示名称 -> DataFrame 列名
        metric_map = METRIC_COLUMNS
        
        target_col = metric_map.get(selected_metric_text)

        # 4. 遍历所有实例进行绘制
        for i, mask_np in enumerate(self.instance_masks):
            # 安全检查：索引范围
            if i >= len(self.instance_confidences):
                break

            score = self.instance_confidences[i]
            if score < confidence_threshold:
                continue
            
            binary_mask = mask_np > 0.5
            if not binary_mask.any():
                continue
            
            color_idx = i % len(self.COLORS)
            color_rgb = self.COLORS[color_idx]
            
            # 计算中心点
            center_x, center_y = self._calculate_center(binary_mask, 
                                                      self.instance_boxes[i] if i < len(self.instance_boxes) else None)
        
            current_area = None
            # 优先从 DataFrame 获取精确计算过的面积
            if df is not None and not df.empty:
                try:
                    current_area = self._metric_row(df,i+1).get('area_um2', float('nan'))
                except:
                    pass
            
            # 如果 DF 还没计算 (比如刚画完框还没点Calculate)，则实时估算
            if current_area is None:
                area_px = np.sum(binary_mask)
                current_area = area_px / (self.scale_factor ** 2)
            from core.analysis_policy import eligible
            if not eligible(mask_np,getattr(self.instance_masks,'context',None),i+1)[0]:current_area=float('nan')

            label_text = self._build_label_text(
                i, '', label_mode, score,
                self.instance_major_axes[i] if i < len(self.instance_major_axes) else None,
                self.instance_minor_axes[i] if i < len(self.instance_minor_axes) else None,
                area_um2=current_area 
            )

            # === 追加 Metric Overlay 数据 ===
            # 只有当 DF 存在、选择了有效指标、且索引在范围内时才显示
            if target_col and df is not None and not df.empty:
                try:
                    # 使用 iloc 确保按行索引获取，不依赖 index 值
                    val = self._metric_row(df,i+1).get(target_col)
                    
                    if val is not None and not pd.isna(val):
                        # 智能格式化
                        if target_col in ["lobe_count", "lobe_count_vg", "neck_count_vg"]:
                            val_str = f"{int(val)}"
                        elif target_col in ["perimeter_um", "feret_diameter_um"]:
                            val_str = f"{val:.1f}μm"
                        else:
                            val_str = f"{val:.2f}"
                        
                        # 获取简短前缀 (取下拉菜单的前几个字母，如 "Circ", "Lobe")
                        short_name = selected_metric_text.split(' ')[0][:4]
                        
                        # 拼接到标签上
                        label_text += f"\n{short_name}:{val_str}"
                except Exception as e:
                    # print(f"Label metric error at index {i}: {e}") # 调试用
                    pass

            # 添加标签到画布
            annotation = self.canvas.ax.text(
                center_x, center_y, label_text,
                color='white',
                fontsize=self.label_font_size,
                fontweight='bold',
                ha='center',
                va='center',
                bbox=dict(boxstyle='round,pad=0.4', facecolor=color_rgb, alpha=0.8)
            )
            self.canvas.instance_annotations.append(annotation)
            
    @staticmethod
    def _metric_row(data,instance_id):
        if isinstance(data,pd.DataFrame):
            if 'instance_id' not in data:return {}
            matches=data[data['instance_id']==instance_id]
            return matches.iloc[0] if not matches.empty else {}
        return next((row for row in data if isinstance(row,dict) and row.get('instance_id')==instance_id),{})

    def _calculate_center(self, binary_mask, box):
        """计算实例中心点"""
        if box is not None and len(box) >= 4:
            # 检查是否为XYXY格式
            if len(box) == 4 and all(isinstance(x, (int, float)) for x in box):
                # 可能是XYXY格式，也可能是center格式
                # 尝试判断：如果第三个值明显小于第一个值，可能是宽度
                if box[2] < box[0]:
                    # 这是center_x, center_y, width, height格式
                    center_x, center_y, width, height = box[:4]
                else:
                    # 这是XYXY格式
                    x0, y0, x1, y1 = box[:4]
                    center_x = (x0 + x1) / 2
                    center_y = (y0 + y1) / 2
                return center_x, center_y
        
        # 使用掩码计算中心点
        ys, xs = np.where(binary_mask)
        center_x = np.mean(xs) if len(xs) > 0 else 0
        center_y = np.mean(ys) if len(ys) > 0 else 0
        return center_x, center_y
    
    def _build_label_text(self, i, prefix, label_mode, score, major_axis, minor_axis, area_um2=None):
        """构建标签文本"""
        label_text = f"{prefix}#{i+1}" if prefix else f"#{i+1}"
        
        # 修复逻辑：实现 Label Mode 1 (Index & Area)
        if label_mode == 1:  # Show Index and Area
            if area_um2 is not None and not np.isfinite(area_um2):
                label_text += "\nArea: N/A"
            elif area_um2 is not None and area_um2 > 0:
                label_text += f"\n{area_um2:.1f}μm²"
            else:
                # 如果没有传入面积，暂时显示占位符或尝试计算（通常由调用者传入）
                label_text += "\nCalc..."
        
        if hasattr(self, 'show_boxes_checkbox') and self.show_boxes_checkbox.isChecked():
            label_text += f"\n{score:.2f}"
        
        # 添加主轴/短轴长度信息到标签
        if self.show_major_axis and major_axis is not None:
            major_length_px = major_axis[0]
            major_length_um = major_length_px / self.scale_factor
            label_text += f"\nMaj:{major_length_um:.1f}μm"
        
        if self.show_minor_axis and minor_axis is not None:
            minor_length_px = minor_axis[0]
            minor_length_um = minor_length_px / self.scale_factor
            label_text += f"\nMin:{minor_length_um:.1f}μm"
        
        return label_text

    def on_segmentation_error(self, error):
        self.set_loading(False)
        QMessageBox.critical(self, "Segmentation Error", f"Failed to segment image:\n{error}")

    def set_loading(self, loading, message=""):
        if loading:
            self.load_llm_btn.setEnabled(False)
            self.unload_llm_btn.setEnabled(False)
            self.send_chat_btn.setEnabled(False)
            self.chat_input.setEnabled(False)
            self.segment_btn.setEnabled(False)
            self.box_segment_btn.setEnabled(False)
            self.calc_phenotype_btn.setEnabled(False)
            self.export_btn.setEnabled(False)
            self.upload_btn.setEnabled(False)
            if message:
                self.status_label.setText(f"⏳ {message}")
                self.status_label.setProperty("class", "loading")
                self.status_label.style().polish(self.status_label)
        else:
            self.status_label.setProperty("class", "")
            self.status_label.style().polish(self.status_label)
            if self.llm_manager.llm_model is None:
                self.load_llm_btn.setEnabled(True)
                self.unload_llm_btn.setEnabled(False)
            else:
                self.load_llm_btn.setEnabled(False)
                self.unload_llm_btn.setEnabled(True)
                if not self.llm_manager.is_llm_generating:
                    self.send_chat_btn.setEnabled(True)
                    self.chat_input.setEnabled(True)
            self.segment_btn.setEnabled(True)
            self.box_segment_btn.setEnabled(True)
            self.calc_phenotype_btn.setEnabled(True)
            self.export_btn.setEnabled(True)
            self.upload_btn.setEnabled(True)

    def update_resource_info(self):
        if torch.cuda.is_available():
            allocated = torch.cuda.memory_allocated() / 1024**3
            if self.gpu_total_memory > 0:
                self.llm_resource_label.setText(f"💾 GPU: {allocated:.2f}/{self.gpu_total_memory:.2f} GB")
            else:
                self.llm_resource_label.setText(f"💾 GPU: {allocated:.2f} GB")
        else:
            self.llm_resource_label.setText("💾 GPU: Not available (CPU only)")

    def calculate_major_axis(self, contour):
        """
        计算轮廓的主轴（最长直径）
        返回：(长度, (起点x, 起点y), (终点x, 终点y))
        """
        # 计算所有点对之间的距离
        distances = cdist(contour, contour)
        
        # 找到最大距离对应的点对索引
        max_idx = np.unravel_index(np.argmax(distances), distances.shape)
        point1 = contour[max_idx[0]]
        point2 = contour[max_idx[1]]
        
        # point1 和 point2 是 (y, x) 格式，转换为 (x, y) 格式
        point1_x, point1_y = point1[1], point1[0]
        point2_x, point2_y = point2[1], point2[0]
        
        # 计算长度
        length = np.sqrt((point2_x - point1_x)**2 + (point2_y - point1_y)**2)
        
        # 返回3个值：长度, 起点, 终点
        return length, (point1_x, point1_y), (point2_x, point2_y)

    def calculate_minor_axis(self, contour, instance_idx):
        """
        计算轮廓的短轴（主轴的垂直平分线与轮廓的交线）
        返回：(长度, (起点x, 起点y), (终点x, 终点y))
        """
        try:
            # 获取主轴信息
            major_axes = self._get_major_axes_by_mode()
            while len(major_axes) <= instance_idx:
                major_axes.append(None)
            
            # 如果主轴数据不存在，先计算主轴
            if major_axes[instance_idx] is None:
                major_length, major_start, major_end = self.calculate_major_axis(contour)
                major_axes[instance_idx] = (major_length, major_start, major_end)
            else:
                major_length, major_start, major_end = major_axes[instance_idx]
            
            # 确保主轴长度大于0
            if major_length <= 0:
                return None, None, None
            
            # 主轴起点和终点
            major_x1, major_y1 = major_start
            major_x2, major_y2 = major_end
            
            # 计算主轴中点
            center_x = (major_x1 + major_x2) / 2
            center_y = (major_y1 + major_y2) / 2
            
            # 主轴方向向量
            major_dx = major_x2 - major_x1
            major_dy = major_y2 - major_y1
            
            # 标准化主轴向量
            major_norm = np.sqrt(major_dx**2 + major_dy**2)
            if major_norm == 0:
                return None, None, None
            major_dx /= major_norm
            major_dy /= major_norm
            
            # 垂直向量（旋转90度）
            perpendicular_dx = -major_dy
            perpendicular_dy = major_dx
            
            # 创建轮廓的路径对象用于判断点是否在轮廓内
            # contour是(y, x)格式，需要转换为(x, y)格式
            contour_points = [(p[1], p[0]) for p in contour]
            contour_path = Path(contour_points)
            
            # 初始化短轴端点
            minor_start = None
            minor_end = None
            
            # 沿着垂直方向寻找与轮廓的交点
            # 向正方向搜索
            for distance in np.linspace(0, 200, 200):
                x_test = center_x + distance * perpendicular_dx
                y_test = center_y + distance * perpendicular_dy
                
                if not contour_path.contains_point((x_test, y_test)):
                    # 找到边界点，回退一步
                    if distance > 0:
                        step = distance - 1
                        minor_end = (center_x + step * perpendicular_dx, center_y + step * perpendicular_dy)
                    break
            
            # 向负方向搜索
            for distance in np.linspace(0, 200, 200):
                x_test = center_x - distance * perpendicular_dx
                y_test = center_y - distance * perpendicular_dy
                
                if not contour_path.contains_point((x_test, y_test)):
                    # 找到边界点，回退一步
                    if distance > 0:
                        step = distance - 1
                        minor_start = (center_x - step * perpendicular_dx, center_y - step * perpendicular_dy)
                    break
            
            # 如果找到两个交点，计算距离
            if minor_start and minor_end:
                x1, y1 = minor_start
                x2, y2 = minor_end
                length = np.sqrt((x2 - x1)**2 + (y2 - y1)**2)
                
                if length > 0:
                    return length, minor_start, minor_end
            
            # 如果找不到有效的交点，尝试在主轴上采样多个点寻找垂直方向的最长弦
            best_length = 0
            best_start = None
            best_end = None
            
            # 在主轴上采样多个点
            for t in np.linspace(0, 1, 10):
                # 主轴上的点
                x_on_major = major_x1 + t * major_dx * major_length
                y_on_major = major_y1 + t * major_dy * major_length
                
                # 沿着垂直方向寻找交点
                start_point = None
                end_point = None
                
                # 向正方向搜索
                for distance in np.linspace(0, 100, 50):
                    x_test = x_on_major + distance * perpendicular_dx
                    y_test = y_on_major + distance * perpendicular_dy
                    
                    if not contour_path.contains_point((x_test, y_test)):
                        if distance > 0:
                            step = distance - 2
                            end_point = (x_on_major + step * perpendicular_dx, y_on_major + step * perpendicular_dy)
                        break
                
                # 向负方向搜索
                for distance in np.linspace(0, 100, 50):
                    x_test = x_on_major - distance * perpendicular_dx
                    y_test = y_on_major - distance * perpendicular_dy
                    
                    if not contour_path.contains_point((x_test, y_test)):
                        if distance > 0:
                            step = distance - 2
                            start_point = (x_on_major - step * perpendicular_dx, y_on_major - step * perpendicular_dy)
                        break
                
                # 如果有两个交点，计算长度
                if start_point and end_point:
                    x1, y1 = start_point
                    x2, y2 = end_point
                    length = np.sqrt((x2 - x1)**2 + (y2 - y1)**2)
                    
                    if length > best_length:
                        best_length = length
                        best_start = start_point
                        best_end = end_point
            
            if best_length > 0:
                return best_length, best_start, best_end
            
            return None, None, None
            
        except Exception as e:
            print(f"Error calculating minor axis for instance {instance_idx}: {e}")
            import traceback
            traceback.print_exc()
            return None, None, None

    # 清除轴线的方法
    def clear_axis_lines(self):
        """清除画布上的轴线"""
        for line in self.major_axis_lines:
            try:
                line.remove()
            except (NotImplementedError, AttributeError):
                pass  # 如果无法移除，就忽略
        for line in self.minor_axis_lines:
            try:
                line.remove()
            except (NotImplementedError, AttributeError):
                pass  # 如果无法移除，就忽略
        self.major_axis_lines = []
        self.minor_axis_lines = []

    def clear_segmentation_results(self):
        """清空所有分割结果"""
        # 清空单模式结果
        self.instance_centers = []
        self.instance_areas_um2 = []
        self.instance_indices = []
        self.segmentation_masks = []
        self.segmentation_scores = []
        self.instance_boxes = []
        self.instance_confidences = []
        self.instance_masks = []
        
        # 清空多模式结果
        self.stomata_masks = []  # 气孔掩码
        self.stomata_boxes = []
        self.stomata_confidences = []
        self.stomata_major_axes = []
        self.stomata_minor_axes = []
        self.stomata_perimeters = []  # 周长 (px)
        self.stomata_circularities = []  # 圆度
        self.stomata_feret_diameters = []  # Feret直径
        self.stomata_convexities = []  # 凸度
        
        self.pavement_masks = []  # 表皮细胞掩码
        self.pavement_boxes = []
        self.pavement_confidences = []
        self.pavement_major_axes = []
        self.pavement_minor_axes = []
        self.pavement_perimeters = []
        self.pavement_circularities = []
        self.pavement_feret_diameters = []
        self.pavement_convexities = []
        
        self.aperture_masks = []  # 孔隙面积掩码
        self.aperture_boxes = []
        self.aperture_confidences = []
        self.aperture_major_axes = []
        self.aperture_minor_axes = []
        self.aperture_perimeters = []
        self.aperture_circularities = []
        self.aperture_feret_diameters = []
        self.aperture_convexities = []
        
        # 清空表型数据
        self.phenotype_data = {
            'stomata': [],
            'pavement': [],
            'aperture': [],
            'summary': {},
            'matched_pairs': []
        }
        
        # 清空画布上的视觉元素
        self.clear_axis_lines()
        if hasattr(self.canvas, 'instance_annotations'):
            for ann in self.canvas.instance_annotations:
                try:
                    ann.remove()
                except:
                    pass
            self.canvas.instance_annotations = []
        
        if hasattr(self.canvas, 'instance_boxes_patches'):
            for patch in self.canvas.instance_boxes_patches:
                try:
                    patch.remove()
                except:
                    pass
            self.canvas.instance_boxes_patches = []
        
        # 更新显示
        self.update_display()

    def update_tile_navigation(self, current_tile, total_tiles):
        """更新瓦片导航信息"""
        self.tile_nav_label.setText(f"🧩 Tile: {current_tile}/{total_tiles}")
        self.prev_tile_btn.setEnabled(current_tile > 1)
        self.next_tile_btn.setEnabled(current_tile < total_tiles)

    def set_tile_image(self, image_array):
        """设置当前显示的瓦片图像"""
        self.current_image_array = image_array
        if self.current_image_array.ndim == 2:
            self.current_image_array = np.stack([self.current_image_array]*3, axis=-1)
        
        # 更新显示
        self.update_display()

    def add_tile_segmentation_results(self, boxes, masks, scores):
        """添加瓦片的分割结果到总结果中"""
        # 将当前瓦片的结果添加到总结果中
        for box, mask, score in zip(boxes, masks, scores):
            self.instance_boxes.append(box)
            self.instance_masks.append(mask)
            self.instance_confidences.append(score)
        
        # 更新显示
        self.update_display()

    # 切换主轴显示的方法
    def toggle_major_axis(self, state):
        """切换主轴显示"""
        self.show_major_axis = (state == Qt.Checked)
        # 如果启用主轴显示且轴线数据不存在或不全，重新计算
        if self.show_major_axis and (self.stomata_masks or self.pavement_masks or self.aperture_masks or self.instance_masks):
            self.recalculate_all_axes()
        self.update_display()

    # 切换短轴显示的方法
    def toggle_minor_axis(self, state):
        """切换短轴显示"""
        self.show_minor_axis = (state == Qt.Checked)
        # 如果启用短轴显示且轴线数据不存在或不全，重新计算
        if self.show_minor_axis and (self.stomata_masks or self.pavement_masks or self.aperture_masks or self.instance_masks):
            self.recalculate_all_axes()
        self.update_display()

    # 新计算所有轴线的方法
    def recalculate_all_axes(self):
        """Keep displayed PCA axes consistent with the shared numeric measurements."""
        from core.measurement_registry import geometry_dataframe,apply_dataframe_state
        from core.mask_cleanup import PREFIXES
        from types import SimpleNamespace
        self.clear_axis_lines()
        threshold=self.confidence_slider.value()/100
        for prefix in PREFIXES.values():
            masks=getattr(self,prefix+'_masks',[])
            df=geometry_dataframe(masks,self.scale_factor,getattr(self,prefix+'_confidences',[]),threshold)
            state=SimpleNamespace(instance_masks=masks,scale_factor=self.scale_factor)
            apply_dataframe_state(state,df)
            setattr(self,prefix+'_major_axes',state.instance_major_axes)
            setattr(self,prefix+'_minor_axes',state.instance_minor_axes)
            perimeters=[float('nan')]*len(masks);circularities=[float('nan')]*len(masks)
            for _,row in df.iterrows():
                i=int(row['instance_id'])-1;perimeters[i]=row['perimeter_um']*self.scale_factor;circularities[i]=row['circularity']
            setattr(self,prefix+'_perimeters',perimeters);setattr(self,prefix+'_circularities',circularities)
        df=geometry_dataframe(self.instance_masks,self.scale_factor,self.instance_confidences,threshold)
        apply_dataframe_state(self,df)

    def _recalculate_single_mode_axes(self):
        """重新计算单模式实例的轴线"""
        if not self.instance_masks:
            return
        
        # 确保数组长度正确
        num_instances = len(self.instance_masks)
        self.instance_major_axes = [None] * num_instances
        self.instance_minor_axes = [None] * num_instances
        
        from skimage import measure
        
        for i, mask_np in enumerate(self.instance_masks):
            binary_mask = mask_np > 0.5
            if binary_mask.any():
                try:
                    contours = measure.find_contours(binary_mask, 0.5)
                    if contours:
                        main_contour = max(contours, key=len)
                        
                        # 计算主轴
                        major_length, major_start, major_end = self.calculate_major_axis(main_contour)
                        self.instance_major_axes[i] = (major_length, major_start, major_end)
                        
                        # 计算短轴
                        minor_length, minor_start, minor_end = self.calculate_minor_axis(main_contour, i)
                        if minor_length and minor_length > 0:
                            self.instance_minor_axes[i] = (minor_length, minor_start, minor_end)
                        else:
                            self.instance_minor_axes[i] = None
                    else:
                        self.instance_major_axes[i] = None
                        self.instance_minor_axes[i] = None
                except Exception as e:
                    print(f"Error calculating axes for instance {i}: {e}")
                    self.instance_major_axes[i] = None
                    self.instance_minor_axes[i] = None
            else:
                self.instance_major_axes[i] = None
                self.instance_minor_axes[i] = None

    def _recalculate_axes_for_mode(self, masks, mode):
        if not masks:
            return
        
        # 获取对应模式的数组
        major_axes = self._get_major_axes_by_mode(mode)
        minor_axes = self._get_minor_axes_by_mode(mode)
        perimeters = self._get_perimeters_by_mode(mode)
        circularities = self._get_circularities_by_mode(mode)
        
        num_instances = len(masks)
        major_axes[:] = [None] * num_instances
        minor_axes[:] = [None] * num_instances
        perimeters[:] = [0] * num_instances
        circularities[:] = [0] * num_instances
        
        from skimage import measure
        
        for i, mask_np in enumerate(masks):
            binary_mask = mask_np > 0.5
            if binary_mask.any():
                try:
                    contours = measure.find_contours(binary_mask, 0.5)
                    if contours:
                        main_contour = max(contours, key=len)
                        
                        # 计算周长
                        perimeters[i] = measure.perimeter(binary_mask)
                        
                        # 计算圆度
                        area = np.sum(binary_mask)
                        circularity = (4 * np.pi * area) / (perimeters[i] ** 2) if perimeters[i] > 0 else 0
                        circularities[i] = circularity
                        
                        # 计算主轴
                        major_length, major_start, major_end = self.calculate_major_axis(main_contour)
                        major_axes[i] = (major_length, major_start, major_end)
                        
                        # 计算短轴
                        minor_length, minor_start, minor_end = self.calculate_minor_axis(main_contour, i)
                        if minor_length and minor_length > 0:
                            minor_axes[i] = (minor_length, minor_start, minor_end)
                        else:
                            minor_axes[i] = None
                    else:
                        major_axes[i] = None
                        minor_axes[i] = None
                        perimeters[i] = 0
                        circularities[i] = 0
                except Exception as e:
                    print(f"Error calculating axes for instance {i} in mode {mode}: {e}")
                    major_axes[i] = None
                    minor_axes[i] = None
                    perimeters[i] = 0
                    circularities[i] = 0
            else:
                major_axes[i] = None
                minor_axes[i] = None
                perimeters[i] = 0
                circularities[i] = 0

    def _get_major_axes_by_mode(self, mode='stomata'):
        if mode == 'stomata':
            return self.stomata_major_axes
        elif mode == 'pavement':
            return self.pavement_major_axes
        elif mode == 'aperture':
            return self.aperture_major_axes
        return []

    def _get_minor_axes_by_mode(self, mode='stomata'):
        if mode == 'stomata':
            return self.stomata_minor_axes
        elif mode == 'pavement':
            return self.pavement_minor_axes
        elif mode == 'aperture':
            return self.aperture_minor_axes
        return []

    def _get_perimeters_by_mode(self, mode='stomata'):
        if mode == 'stomata':
            return self.stomata_perimeters
        elif mode == 'pavement':
            return self.pavement_perimeters
        elif mode == 'aperture':
            return self.aperture_perimeters
        return []

    def _get_circularities_by_mode(self, mode='stomata'):
        if mode == 'stomata':
            return self.stomata_circularities
        elif mode == 'pavement':
            return self.pavement_circularities
        elif mode == 'aperture':
            return self.aperture_circularities
        return []

    def on_scroll(self, event):
        """处理滚轮事件 - 用于缩放图像（在校准和正常模式下都可用）"""
        if event.inaxes != self.canvas.ax:
            return
        
        current_size = self.size_slider.value()
        xlim = self.canvas.ax.get_xlim()
        ylim = self.canvas.ax.get_ylim()
        if event.button == 'up':
            new_size = min(current_size * 1.1, self.max_display_size)
        elif event.button == 'down':
            new_size = max(current_size / 1.1, self.size_slider.minimum())
        else:
            return
        
        # 更新滑块值，这会触发 on_size_change 并自动调整显示
        self.size_slider.setValue(int(new_size))
        
        # 获取鼠标当前位置（缩放中心点）
        xdata = event.xdata
        ydata = event.ydata
        if xdata is None or ydata is None:
            return
        
        # 基于鼠标位置进行智能缩放
        scale = current_size / new_size
        
        # 计算新的显示范围
        new_width = (xlim[1] - xlim[0]) * scale
        new_height = (ylim[1] - ylim[0]) * scale
        left = xdata - (xdata - xlim[0]) * scale
        bottom = ydata - (ydata - ylim[0]) * scale
        
        # 应用新的显示范围
        self.canvas.ax.set_xlim([left, left + new_width])
        self.canvas.ax.set_ylim([bottom, bottom + new_height])
        self.canvas.draw_idle()
        
        # 保存当前显示范围
        self.current_xlim = self.canvas.ax.get_xlim()
        self.current_ylim = self.canvas.ax.get_ylim()

    def on_load_scale_image(self):
        """ 加载标尺图像，并启用关闭按钮"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Open Scale Bar Image", "", 
            "Images (*.png *.jpg *.jpeg *.bmp *.tif *.tiff);;All Files (*.*)"
        )
        
        if not file_path:
            return

        try:
            # 读取图像
            image = Image.open(file_path).convert("RGB")
            try:
                from PIL import ImageOps
                image = ImageOps.exif_transpose(image)
            except:
                pass
                
            # 保存之前的图像状态（可选，如果想实现"返回上一张"功能）
            # self.previous_image_array = self.current_image_array 
            
            self.current_image = image
            # [Fix] 统一变量名，确保显示正常
            self.current_image_array = np.array(image)
            self.temp_scale_array = self.current_image_array # 标记为标尺图
            
            # 暂时清空分割结果以显示纯净的标尺图
            self.canvas.ax.cla()
            self.canvas.ax.imshow(self.current_image_array)
            self.canvas.ax.axis('off')
            self.canvas.draw_idle()
            
            self.resize_figure()
            
            # 更新UI状态
            self.status_label.setText("Scale image loaded. Draw a reference line.")
            if hasattr(self, 'start_measure_btn'):
                self.start_measure_btn.setEnabled(True)
            
            # [New] 启用移除按钮
            if hasattr(self, 'remove_scale_img_btn'):
                self.remove_scale_img_btn.setEnabled(True)

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load image: {str(e)}")

    def on_remove_scale_image(self):
        """移除标尺图像，清空画布"""
        # 1. 清空当前图像数据
        self.current_image = None
        self.current_image_array = None
        self.temp_scale_array = None
        
        # 2. 清空画布
        self.canvas.ax.cla()
        self.canvas.ax.axis('off')
        self.canvas.draw_idle()
        
        # 3. 更新按钮状态
        if hasattr(self, 'start_measure_btn'):
            self.start_measure_btn.setEnabled(False)
        if hasattr(self, 'remove_scale_img_btn'):
            self.remove_scale_img_btn.setEnabled(False)
            
        # 4. 退出校准模式（如果正在进行）
        if self.calibrating_scale:
            self.calibrating_scale = False
            self.setCursor(Qt.ArrowCursor)
            
        self.status_label.setText("Image unloaded. Ready to load biological sample.")

    def on_calibrate_scale(self):
        """激活画线测量模式"""
        if self.current_image_array is None:
            QMessageBox.warning(self, "Warning", "Please load a scale image first.")
            return

        self.calibrating_scale = True
        
        # 禁用其他冲突模式
        self.drawing_box = False 
        self.panning = False
        if hasattr(self, 'enable_drawing_checkbox'):
            self.enable_drawing_checkbox.setChecked(False)
        
        self.status_label.setText("📏 Calibration Mode: Click and drag to draw a line along the scale bar.")
        self.setCursor(Qt.CrossCursor)

    def on_press(self, event):
        """鼠标按下事件：处理平移或开始绘制矩形"""
        # === 准模式逻辑 ===
        if self.calibrating_scale:
            self.scale_line_start = (event.xdata, event.ydata)
            # 如果之前有残留的线，先清除
            if self.scale_line:
                try:
                    self.scale_line.remove()
                except:
                    pass
                self.scale_line = None
            
            # 创建新的线对象
            self.scale_line = Line2D([event.xdata, event.xdata], [event.ydata, event.ydata], 
                                     color='cyan', linewidth=2, marker='+', markersize=10)
            self.canvas.ax.add_line(self.scale_line)
            self.canvas.draw_idle()
            return

        if event.button == 1 and event.inaxes == self.canvas.ax:
            if self.enable_drawing:
                # === 绘制逻辑 ===
                self.drawing_box = True
                self.box_start = (event.xdata, event.ydata)
                
                # 根据当前模式决定颜色
                # Include (positive) = Green, Exclude (negative) = Red
                if self.box_mode == "positive":
                    edge_color = '#10b981'  # 绿色
                    face_color = 'rgba(16, 185, 129, 0.1)' # 极淡的绿色填充
                else:
                    edge_color = '#ef4444'  # 红色
                    face_color = 'rgba(239, 68, 68, 0.1)' # 极淡的红色填充
                
                # 创建新矩形 (注意：不再清除旧矩形，从而支持多个)
                self.current_rect = Rectangle(
                    self.box_start, 0, 0,
                    linewidth=2, 
                    edgecolor=edge_color, 
                    facecolor='none', # 暂时设为none，保持清晰
                    linestyle='solid'
                )
                self.canvas.ax.add_patch(self.current_rect)
                self.canvas.draw_idle()
            else:
                # === 平移逻辑 ===
                self.panning = True
                self.pan_start = (event.xdata, event.ydata)
                self.pan_lim_start = (self.canvas.ax.get_xlim(), self.canvas.ax.get_ylim())

    def on_release(self, event):
        """鼠标释放事件：结束绘制并保存矩形数据"""
        # === 校准模式逻辑 ===
        # 处理校准画线结束
        if self.calibrating_scale and self.scale_line_start:
            if event.inaxes != self.canvas.ax:
                return

            x0, y0 = self.scale_line_start
            x1, y1 = event.xdata, event.ydata
            
            # 1. 计算像素距离
            dist_px = np.sqrt((x1 - x0)**2 + (y1 - y0)**2)
            
            if dist_px < 5:
                self.status_label.setText("⚠️ Line too short. Please try again.")
                return

            # 2. 弹出对话框输入实际长度
            real_dist, ok = QInputDialog.getDouble(
                self, "Set Scale", 
                f"Pixel Distance: {dist_px:.1f} px\n\nEnter known physical length (μm):", 
                value=100.0, decimals=2
            )
            
            if ok and real_dist > 0:
                # 3. 计算并更新比例尺
                new_scale = dist_px / real_dist
                self.scale_factor = new_scale
                
                # 更新 UI
                if hasattr(self, 'scale_spinbox'):
                    self.scale_spinbox.setValue(new_scale)
                
                self.status_label.setText(f"✅ Scale calibrated: {new_scale:.4f} px/μm")
                
                # 可选：询问是否要清除画的线
                self.scale_line.remove()
                self.scale_line = None
                self.canvas.draw_idle()
                
            # 退出校准模式
            self.calibrating_scale = False
            self.setCursor(Qt.ArrowCursor)
            self.scale_line_start = None
            return

        if self.drawing_box and self.current_rect:
            self.drawing_box = False
            
            # 获取最终坐标
            x0, y0 = self.box_start
            x1, y1 = event.xdata, event.ydata
            
            # 只有当矩形有一定大小时才保存 (避免误触)
            if abs(x1 - x0) > 5 and abs(y1 - y0) > 5:
                # 标准化坐标 [min, min, max, max]
                box_coords = [min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)]
                
                # 保存矩形对象到列表 (以便后续清除)
                self.user_drawn_patches.append(self.current_rect)
                
                # 保存数据到列表 (用于分割逻辑)
                self.user_roi_data.append({
                    'box': box_coords,
                    'mode': self.box_mode  # 'positive' or 'negative'
                })
                
                count = len(self.user_roi_data)
                self.status_label.setText(f"📦 Added Box #{count} ({self.box_mode}). Click 'Segment with Box' to process.")
            else:
                # 矩形太小，移除
                try:
                    self.current_rect.remove()
                    self.canvas.draw_idle()
                except:
                    pass
            
            # 重置当前临时矩形指针
            self.current_rect = None
            
        self.panning = False

    def on_motion(self, event):
        """鼠标移动事件：更新绘制中的矩形大小或执行平移"""
        if event.inaxes != self.canvas.ax:
            return
        
        # === 校准模式逻辑 ===
        if self.calibrating_scale and self.scale_line_start and self.scale_line:
            # 更新线的终点
            self.scale_line.set_data([self.scale_line_start[0], event.xdata], 
                                     [self.scale_line_start[1], event.ydata])
            self.canvas.draw_idle()
            return

        if self.drawing_box and self.box_start and self.current_rect:
            # 更新正在绘制的矩形大小
            x0, y0 = self.box_start
            x1, y1 = event.xdata, event.ydata
            self.current_rect.set_width(x1 - x0)
            self.current_rect.set_height(y1 - y0)
            self.canvas.draw_idle()
            
        elif self.panning:
            # 执行平移
            dx = event.xdata - self.pan_start[0]
            dy = event.ydata - self.pan_start[1]
            xlim_start, ylim_start = self.pan_lim_start
            self.canvas.ax.set_xlim([xlim_start[0] - dx, xlim_start[1] - dx])
            self.canvas.ax.set_ylim([ylim_start[0] - dy, ylim_start[1] - dy])
            self.canvas.draw_idle()

    def on_preset_selected(self, preset):
        """处理预设模板选择"""
        descriptions = {
            "🥯 Stomata Mode": "stoma",
            "🧩 Pavement-cell Mode": "pavement-cell",
            "🕳️ Stomatal Aperture Area Mode": "area"
        }
        prompt = descriptions.get(preset, "")
        self.text_input.setText(prompt)
        self.current_mode = preset.lower().replace(' mode', '').replace('-', '_') 
        self.status_label.setText(f"📝 Preset selected: {preset}")

    def on_text_prompt(self):
        """Use the shared segmentation controller for new and restored projects."""
        self.segmentation_manager.on_text_prompt()

    def on_full_phenotype_analysis(self):
        """自动运行所有模式分割并计算表型"""
        if self.sam3_manager.processor is None or not self.segmentation_manager.ensure_model_state():
            QMessageBox.warning(self, "Warning", "Please load model and image first")
            return
        
        # 定义所有预设模式及其提示词
        presets = {
            'stomata mode': "stoma",
            'pavement-cell mode': "pavement-cell",
            'stomatal_aperture_area mode': "area"
        }
        
        # 显示进度对话框
        from ui.localized_widgets import QProgressDialog
        from PyQt5.QtCore import Qt
        progress = QProgressDialog("Running full phenotype analysis...", "Cancel", 0, 3, self)
        progress.setWindowTitle("Full Phenotype Analysis")
        progress.setWindowModality(Qt.WindowModal)
        progress.setCancelButton(None)  # 禁用取消按钮
        progress.show()
        
        try:
            # 逐步执行所有模式分割
            for i, (mode, prompt) in enumerate(presets.items()):
                progress.setValue(i)
                progress.setLabelText(f"Segmenting {mode}...")
                
                self.current_mode = mode
                self.text_input.setText(prompt)
                self.on_text_prompt()
                
                # 处理事件队列
                from PyQt5.QtCore import QCoreApplication
                QCoreApplication.processEvents()
            
            progress.setValue(3)
            
            # 计算完整表型
            self.segmentation_manager.on_calc_phenotype()
            
            progress.close()
            
            QMessageBox.information(self, "Success", "Full phenotype analysis completed!")
            
        except Exception as e:
            progress.close()
            QMessageBox.critical(self, "Error", f"Full phenotype analysis failed: {str(e)}")

    def save_current_to_batch_results(self):
        """将当前图片的分割结果保存到批量结果中"""
        if not self.batch_mode or self.current_image_index >= len(self.image_paths):
            return
        
        current_path = self.image_paths[self.current_image_index]
        
        # 查找是否已存在该图片的结果
        existing_index = -1
        for i, result in enumerate(self.batch_results):
            if result['image_path'] == current_path:
                existing_index = i
                break
        
        # 准备结果数据
        result_data = {
            'image_path': current_path,
            'image_name': os.path.basename(current_path),
            'prompt': self.current_prompt,
            'stomata_masks': self.stomata_masks.copy() if hasattr(self, 'stomata_masks') else [],
            'pavement_masks': self.pavement_masks.copy() if hasattr(self, 'pavement_masks') else [],
            'aperture_masks': self.aperture_masks.copy() if hasattr(self, 'aperture_masks') else [],
            'stomata_boxes': self.stomata_boxes.copy() if hasattr(self, 'stomata_boxes') else [],
            'pavement_boxes': self.pavement_boxes.copy() if hasattr(self, 'pavement_boxes') else [],
            'aperture_boxes': self.aperture_boxes.copy() if hasattr(self, 'aperture_boxes') else [],
            'stomata_confidences': self.stomata_confidences.copy() if hasattr(self, 'stomata_confidences') else [],
            'pavement_confidences': self.pavement_confidences.copy() if hasattr(self, 'pavement_confidences') else [],
            'aperture_confidences': self.aperture_confidences.copy() if hasattr(self, 'aperture_confidences') else [],
            'stomata_major_axes': self.stomata_major_axes.copy() if hasattr(self, 'stomata_major_axes') else [],
            'pavement_major_axes': self.pavement_major_axes.copy() if hasattr(self, 'pavement_major_axes') else [],
            'aperture_major_axes': self.aperture_major_axes.copy() if hasattr(self, 'aperture_major_axes') else [],
            'stomata_minor_axes': self.stomata_minor_axes.copy() if hasattr(self, 'stomata_minor_axes') else [],
            'pavement_minor_axes': self.pavement_minor_axes.copy() if hasattr(self, 'pavement_minor_axes') else [],
            'aperture_minor_axes': self.aperture_minor_axes.copy() if hasattr(self, 'aperture_minor_axes') else [],
            'stomata_perimeters': self.stomata_perimeters.copy() if hasattr(self, 'stomata_perimeters') else [],
            'pavement_perimeters': self.pavement_perimeters.copy() if hasattr(self, 'pavement_perimeters') else [],
            'aperture_perimeters': self.aperture_perimeters.copy() if hasattr(self, 'aperture_perimeters') else [],
            'phenotype_data': self.phenotype_data.copy() if hasattr(self, 'phenotype_data') else {},
            'scale_factor': self.scale_factor
        }
        
        if existing_index >= 0:
            # 更新现有结果
            self.batch_results[existing_index] = result_data
        else:
            # 添加新结果
            self.batch_results.append(result_data)

    def on_scale_factor_changed(self, value):
        """处理比例因子变化"""
        self.scale_factor = value
        self.status_label.setText(f"📏 Scale factor set to: {value:.2f} px/μm")
        
        # 如果已经有分割结果，重新计算表型
        if (self.stomata_masks or self.pavement_masks or self.aperture_masks or 
            self.instance_masks):
            self.segmentation_manager.on_calc_phenotype()

    def on_confidence_threshold_changed(self, value):
        """处理置信度阈值变化"""
        confidence = value / 100.0
        if hasattr(self, 'confidence_threshold_label'):
            self.confidence_threshold_label.setText(f"{confidence:.2f}")
        
        # 更新显示，根据新的阈值过滤显示结果
        self.update_display()
        self.status_label.setText(f"📊 Confidence threshold set to: {confidence:.2f}")

    # 新增：表型计算方法
    def calculate_comprehensive_phenotypes(self):
        from core.phenotype_calculator import PhenotypeCalculator
        from core.mask_cleanup import CATEGORY_ATTRS,PREFIXES
        self.review_manager.ensure_active()
        calculator=PhenotypeCalculator(self.scale_factor);tables={}
        for category,attr in CATEGORY_ATTRS.items():
            data=getattr(self.segmentation_manager,attr,None)
            if data is not None:
                tables[category]=calculator.calculate_basic_properties(data['masks'],data.get('boxes'),data.get('confidences'))
        import pandas as pd
        h,w=self.current_image_array.shape[:2] if self.current_image_array is not None else (0,0)
        report=calculator.generate_comprehensive_report(tables.get('stoma',pd.DataFrame()),tables.get('pavement-cell',pd.DataFrame()),tables.get('area'),h*w/self.scale_factor**2)
        self.phenotype_data={PREFIXES[c]:df.to_dict('records') for c,df in tables.items()}
        self.phenotype_data.update(summary=report,matched_pairs=[])
        return self.phenotype_data

    def _calculate_stomata_phenotypes(self, confidence_threshold):
        """计算气孔表型参数"""
        phenotypes = []
        
        for i, mask_np in enumerate(self.stomata_masks):
            # 检查置信度阈值
            if i < len(self.stomata_confidences) and self.stomata_confidences[i] < confidence_threshold:
                continue
            
            binary_mask = mask_np > 0.5
            if not binary_mask.any():
                continue
            
            try:
                # 基础参数
                area_px = np.sum(binary_mask)
                area_um2 = area_px / (self.scale_factor ** 2)
                
                # 周长
                perimeter_px = self.stomata_perimeters[i] if i < len(self.stomata_perimeters) else 0
                perimeter_um = perimeter_px / self.scale_factor
                
                # 主轴长度
                major_length_um = 0
                if i < len(self.stomata_major_axes) and self.stomata_major_axes[i] is not None:
                    major_length_px = self.stomata_major_axes[i][0]
                    major_length_um = major_length_px / self.scale_factor
                
                # 短轴长度
                minor_length_um = 0
                if i < len(self.stomata_minor_axes) and self.stomata_minor_axes[i] is not None:
                    minor_length_px = self.stomata_minor_axes[i][0]
                    minor_length_um = minor_length_px / self.scale_factor
                
                # 长宽比
                aspect_ratio = major_length_um / minor_length_um if minor_length_um > 0 else 0
                
                # 圆度
                circularity = self._calculate_circularity(binary_mask)
                
                # Feret直径
                feret_diameter_um = self._calculate_feret_diameter(binary_mask) / self.scale_factor
                
                # 凸度
                convexity = self._calculate_convexity(binary_mask)
                
                # 紧凑度
                compactness = (perimeter_um ** 2) / (4 * np.pi * area_um2) if area_um2 > 0 else 0
                
                # 形态参数
                morphology = self._calculate_morphology_parameters(binary_mask)
                
                phenotypes.append({
                    'id': i + 1,
                    'confidence': self.stomata_confidences[i] if i < len(self.stomata_confidences) else 0,
                    'area_px': area_px,
                    'area_um2': area_um2,
                    'perimeter_px': perimeter_px,
                    'perimeter_um': perimeter_um,
                    'major_length_um': major_length_um,
                    'minor_length_um': minor_length_um,
                    'aspect_ratio': aspect_ratio,
                    'circularity': circularity,
                    'feret_diameter_um': feret_diameter_um,
                    'convexity': convexity,
                    'compactness': compactness,
                    'morphology': morphology,
                    'bounding_box': self.stomata_boxes[i] if i < len(self.stomata_boxes) else []
                })
                
            except Exception as e:
                print(f"Error calculating phenotype for stomata {i}: {e}")
                continue
        
        return phenotypes

    def _calculate_pavement_phenotypes(self, confidence_threshold):
        """计算表皮细胞表型参数"""
        phenotypes = []
        
        for i, mask_np in enumerate(self.pavement_masks):
            # 检查置信度阈值
            if i < len(self.pavement_confidences) and self.pavement_confidences[i] < confidence_threshold:
                continue
            
            binary_mask = mask_np > 0.5
            if not binary_mask.any():
                continue
            
            try:
                # 基础参数
                area_px = np.sum(binary_mask)
                area_um2 = area_px / (self.scale_factor ** 2)
                
                # 周长
                perimeter_px = self.pavement_perimeters[i] if i < len(self.pavement_perimeters) else 0
                perimeter_um = perimeter_px / self.scale_factor
                
                # 主轴长度
                major_length_um = 0
                if i < len(self.pavement_major_axes) and self.pavement_major_axes[i] is not None:
                    major_length_px = self.pavement_major_axes[i][0]
                    major_length_um = major_length_px / self.scale_factor
                
                # 短轴长度
                minor_length_um = 0
                if i < len(self.pavement_minor_axes) and self.pavement_minor_axes[i] is not None:
                    minor_length_px = self.pavement_minor_axes[i][0]
                    minor_length_um = minor_length_px / self.scale_factor
                
                # 长宽比
                aspect_ratio = major_length_um / minor_length_um if minor_length_um > 0 else 0
                
                # 圆度
                circularity = self._calculate_circularity(binary_mask)
                
                # Feret直径
                feret_diameter_um = self._calculate_feret_diameter(binary_mask) / self.scale_factor
                
                # 凸度
                convexity = self._calculate_convexity(binary_mask)
                
                # 细胞复杂度
                complexity = (perimeter_um ** 2) / area_um2 if area_um2 > 0 else 0
                
                phenotypes.append({
                    'id': i + 1,
                    'confidence': self.pavement_confidences[i] if i < len(self.pavement_confidences) else 0,
                    'area_px': area_px,
                    'area_um2': area_um2,
                    'perimeter_px': perimeter_px,
                    'perimeter_um': perimeter_um,
                    'major_length_um': major_length_um,
                    'minor_length_um': minor_length_um,
                    'aspect_ratio': aspect_ratio,
                    'circularity': circularity,
                    'feret_diameter_um': feret_diameter_um,
                    'convexity': convexity,
                    'complexity': complexity,
                    'bounding_box': self.pavement_boxes[i] if i < len(self.pavement_boxes) else []
                })
                
            except Exception as e:
                print(f"Error calculating phenotype for pavement cell {i}: {e}")
                continue
        
        return phenotypes

    def _calculate_aperture_phenotypes(self, confidence_threshold):
        """计算孔隙表型参数"""
        phenotypes = []
        
        for i, mask_np in enumerate(self.aperture_masks):
            # 检查置信度阈值
            if i < len(self.aperture_confidences) and self.aperture_confidences[i] < confidence_threshold:
                continue
            
            binary_mask = mask_np > 0.5
            if not binary_mask.any():
                continue
            
            try:
                # 基础参数
                area_px = np.sum(binary_mask)
                area_um2 = area_px / (self.scale_factor ** 2)
                
                # 周长
                perimeter_px = self.aperture_perimeters[i] if i < len(self.aperture_perimeters) else 0
                perimeter_um = perimeter_px / self.scale_factor
                
                # 主轴长度（孔径宽度）
                major_length_um = 0
                if i < len(self.aperture_major_axes) and self.aperture_major_axes[i] is not None:
                    major_length_px = self.aperture_major_axes[i][0]
                    major_length_um = major_length_px / self.scale_factor
                
                # 短轴长度（孔径长度）
                minor_length_um = 0
                if i < len(self.aperture_minor_axes) and self.aperture_minor_axes[i] is not None:
                    minor_length_px = self.aperture_minor_axes[i][0]
                    minor_length_um = minor_length_px / self.scale_factor
                
                # 孔径开度比（孔径面积/气孔面积）
                aperture_ratio = 0  # 将在匹配时计算
                
                # 圆度
                circularity = self._calculate_circularity(binary_mask)
                
                phenotypes.append({
                    'id': i + 1,
                    'confidence': self.aperture_confidences[i] if i < len(self.aperture_confidences) else 0,
                    'area_px': area_px,
                    'area_um2': area_um2,
                    'perimeter_px': perimeter_px,
                    'perimeter_um': perimeter_um,
                    'major_length_um': major_length_um,  # 孔径宽度
                    'minor_length_um': minor_length_um,  # 孔径长度
                    'circularity': circularity,
                    'aperture_ratio': aperture_ratio,
                    'bounding_box': self.aperture_boxes[i] if i < len(self.aperture_boxes) else []
                })
                
            except Exception as e:
                print(f"Error calculating phenotype for aperture {i}: {e}")
                continue
        
        return phenotypes

    def _match_stomata_apertures(self, stomata_phenotypes, aperture_phenotypes):
        """匹配气孔和孔隙"""
        matched_pairs = []
        
        if not stomata_phenotypes or not aperture_phenotypes:
            return matched_pairs
        
        # 获取最小面积阈值
        min_area_threshold = self.min_area_threshold_input.value() if hasattr(self, 'min_area_threshold_input') else 5.0
        
        for stomata_idx, stomata in enumerate(stomata_phenotypes):
            best_match_idx = -1
            max_overlap_ratio = 0
            
            stomata_mask = self.stomata_masks[stomata_idx] > 0.5
            
            for aperture_idx, aperture in enumerate(aperture_phenotypes):
                aperture_mask = self.aperture_masks[aperture_idx] > 0.5
                
                # 计算重叠面积
                overlap = np.sum(np.logical_and(stomata_mask, aperture_mask))
                stomata_area = np.sum(stomata_mask)
                
                if stomata_area > 0:
                    overlap_ratio = overlap / stomata_area
                    
                    # 如果重叠比例大于阈值且是当前最佳匹配
                    if overlap_ratio > 0.1 and overlap_ratio > max_overlap_ratio:
                        max_overlap_ratio = overlap_ratio
                        best_match_idx = aperture_idx
            
            if best_match_idx >= 0:
                aperture = aperture_phenotypes[best_match_idx]
                
                # 计算孔径开度比
                aperture_ratio = aperture['area_um2'] / stomata['area_um2'] if stomata['area_um2'] > 0 else 0
                
                # 更新孔隙的孔径开度比
                aperture_phenotypes[best_match_idx]['aperture_ratio'] = aperture_ratio
                
                matched_pairs.append({
                    'stomata_id': stomata['id'],
                    'aperture_id': aperture['id'],
                    'overlap_ratio': max_overlap_ratio,
                    'aperture_ratio': aperture_ratio,
                    'stomata_area_um2': stomata['area_um2'],
                    'aperture_area_um2': aperture['area_um2']
                })
        
        return matched_pairs

    def _calculate_summary_statistics(self, stomata_phenotypes, pavement_phenotypes, aperture_phenotypes, matched_pairs):
        """计算汇总统计"""
        summary = {}
        
        if self.current_image_array is None:
            return summary
        
        # 1. 图像基本信息
        img_h, img_w = self.current_image_array.shape[:2]
        image_area_px = img_h * img_w
        image_area_um2 = image_area_px / (self.scale_factor ** 2)
        image_area_mm2 = image_area_um2 / 1e6
        
        summary['image_info'] = {
            'width_px': img_w,
            'height_px': img_h,
            'area_px': image_area_px,
            'area_um2': image_area_um2,
            'area_mm2': image_area_mm2,
            'scale_factor_px_per_um': self.scale_factor
        }
        
        # 2. 气孔统计
        stomata_count = len(stomata_phenotypes)
        pavement_count = len(pavement_phenotypes)
        aperture_count = len(aperture_phenotypes)
        
        summary['counts'] = {
            'stomata': stomata_count,
            'pavement_cells': pavement_count,
            'apertures': aperture_count,
            'matched_pairs': len(matched_pairs)
        }
        
        # 3. 气孔密度 (stomata/mm²)
        stomatal_density = stomata_count / image_area_mm2 if image_area_mm2 > 0 else 0
        
        # 4. 气孔指数 (%) = 气孔数 / (气孔数 + 表皮细胞数) * 100
        total_cells = stomata_count + pavement_count
        stomatal_index = (stomata_count / total_cells * 100) if total_cells > 0 else 0
        
        summary['density_index'] = {
            'stomatal_density_per_mm2': stomatal_density,
            'stomatal_index_percent': stomatal_index,
            'pavement_cell_density_per_mm2': pavement_count / image_area_mm2 if image_area_mm2 > 0 else 0
        }
        
        # 5. 面积统计
        if stomata_phenotypes:
            stomata_areas = [s['area_um2'] for s in stomata_phenotypes]
            summary['stomata_area'] = self._calculate_statistics(stomata_areas, 'um²')
        
        if pavement_phenotypes:
            pavement_areas = [p['area_um2'] for p in pavement_phenotypes]
            summary['pavement_area'] = self._calculate_statistics(pavement_areas, 'um²')
        
        if aperture_phenotypes:
            aperture_areas = [a['area_um2'] for a in aperture_phenotypes]
            summary['aperture_area'] = self._calculate_statistics(aperture_areas, 'um²')
        
        # 6. 主轴长度统计
        if stomata_phenotypes:
            stomata_major_lengths = [s['major_length_um'] for s in stomata_phenotypes]
            summary['stomata_major_length'] = self._calculate_statistics(stomata_major_lengths, 'um')
        
        # 7. 短轴长度统计
        if stomata_phenotypes:
            stomata_minor_lengths = [s['minor_length_um'] for s in stomata_phenotypes]
            summary['stomata_minor_length'] = self._calculate_statistics(stomata_minor_lengths, 'um')
        
        # 8. 长宽比统计
        if stomata_phenotypes:
            stomata_aspect_ratios = [s['aspect_ratio'] for s in stomata_phenotypes if s['aspect_ratio'] > 0]
            summary['stomata_aspect_ratio'] = self._calculate_statistics(stomata_aspect_ratios, 'ratio')
        
        # 9. 圆度统计
        if stomata_phenotypes:
            stomata_circularities = [s['circularity'] for s in stomata_phenotypes]
            summary['stomata_circularity'] = self._calculate_statistics(stomata_circularities, 'unitless')
        
        # 10. 孔径开度比统计
        if matched_pairs:
            aperture_ratios = [p['aperture_ratio'] for p in matched_pairs]
            summary['aperture_ratio'] = self._calculate_statistics(aperture_ratios, 'ratio')
        
        # 11. 孔隙宽度统计（孔径主轴）
        if aperture_phenotypes:
            aperture_widths = [a['major_length_um'] for a in aperture_phenotypes]
            summary['aperture_width'] = self._calculate_statistics(aperture_widths, 'um')
        
        # 12. 孔隙长度统计（孔径短轴）
        if aperture_phenotypes:
            aperture_lengths = [a['minor_length_um'] for a in aperture_phenotypes]
            summary['aperture_length'] = self._calculate_statistics(aperture_lengths, 'um')
        
        # 13. 表皮细胞复杂度统计
        if pavement_phenotypes:
            pavement_complexities = [p['complexity'] for p in pavement_phenotypes]
            summary['pavement_complexity'] = self._calculate_statistics(pavement_complexities, 'unitless')
        
        return summary

    def _calculate_statistics(self, values, unit):
        """计算统计值（平均值、标准差、最小值、最大值）"""
        if not values:
            return {
                'mean': 0,
                'std': 0,
                'min': 0,
                'max': 0,
                'median': 0,
                'unit': unit
            }
        
        values_array = np.array(values)
        return {
            'mean': float(np.mean(values_array)),
            'std': float(np.std(values_array)),
            'min': float(np.min(values_array)),
            'max': float(np.max(values_array)),
            'median': float(np.median(values_array)),
            'unit': unit
        }

    def _calculate_circularity(self, binary_mask):
        """计算圆度：4π * 面积 / 周长²"""
        area = np.sum(binary_mask)
        if area == 0:
            return 0
        
        # 使用skimage计算周长
        from skimage import measure
        perimeter = measure.perimeter(binary_mask)
        
        if perimeter == 0:
            return 0
        
        circularity = (4 * np.pi * area) / (perimeter ** 2)
        return circularity

    def _calculate_feret_diameter(self, binary_mask):
        """计算Feret直径（最大卡尺直径）"""
        # 找到所有轮廓点
        y_indices, x_indices = np.where(binary_mask)
        if len(x_indices) == 0:
            return 0
        
        points = np.column_stack([x_indices, y_indices])
        
        # 计算所有点对之间的距离
        distances = cdist(points, points)
        
        # 返回最大距离
        return np.max(distances)

    def _calculate_convexity(self, binary_mask):
        """计算凸度：凸包周长 / 实际周长"""
        from skimage import measure
        
        # 计算实际周长
        perimeter = measure.perimeter(binary_mask)
        if perimeter == 0:
            return 0
        
        # 计算凸包
        try:
            from scipy.spatial import ConvexHull
            y_indices, x_indices = np.where(binary_mask)
            if len(x_indices) < 3:
                return 1.0
            
            points = np.column_stack([x_indices, y_indices])
            hull = ConvexHull(points)
            
            # 计算凸包周长
            hull_points = points[hull.vertices]
            hull_perimeter = np.sum(np.sqrt(np.sum((hull_points - np.roll(hull_points, 1, axis=0))**2, axis=1)))
            
            convexity = hull_perimeter / perimeter
            return convexity
            
        except Exception as e:
            print(f"Error calculating convexity: {e}")
            return 1.0

    def _calculate_morphology_parameters(self, binary_mask):
        """计算形态参数"""
        morphology = {}
        
        try:
            # 计算矩
            from skimage import measure
            props = measure.regionprops(binary_mask.astype(np.uint8))
            
            if props:
                prop = props[0]
                
                # Hu矩（形状描述子）
                hu_moments = prop.moments_hu
                morphology['hu_moments'] = hu_moments.tolist()
                
                # 偏心率
                morphology['eccentricity'] = prop.eccentricity
                
                # 等效直径
                morphology['equivalent_diameter'] = prop.equivalent_diameter
                
                # 紧密度
                morphology['solidity'] = prop.solidity
                
                # 延伸度
                morphology['extent'] = prop.extent
                
                # 方向
                morphology['orientation'] = prop.orientation
                
        except Exception as e:
            print(f"Error calculating morphology parameters: {e}")
        
        return morphology

    def export_phenotype_data(self, file_path):
        from pathlib import Path
        import pandas as pd
        from core.phenotype_calculator import PhenotypeCalculator
        from core.measurement_registry import metric_definitions,MEASUREMENT_VERSION
        try:
            self.calculate_comprehensive_phenotypes()
            tables={key:pd.DataFrame(self.phenotype_data.get(key,[])) for key in ('stomata','pavement','aperture')}
            path=Path(file_path)
            if path.suffix.lower()=='.xlsx':
                return bool(PhenotypeCalculator(self.scale_factor).export_to_csv(tables['stomata'],tables['pavement'],tables['aperture'],self.phenotype_data['summary'],str(path)))
            if path.suffix.lower()=='.csv':
                rows=[]
                for category,df in tables.items():
                    if not df.empty:
                        df=df.copy();df.insert(0,'class',category);rows.append(df)
                (pd.concat(rows,ignore_index=True) if rows else pd.DataFrame(columns=['class','instance_id'])).to_csv(path,index=False,encoding='utf-8-sig')
                path.with_suffix('.definitions.json').write_text(json.dumps(metric_definitions(),indent=2),encoding='utf-8')
            else:
                if path.suffix.lower()!='.json':path=Path(str(path)+'.json')
                path.write_text(json.dumps({'software':'EpiReasoner','measurement_version':MEASUREMENT_VERSION,'phenotype_data':self.phenotype_data,'definitions':metric_definitions()},indent=2,default=lambda x:x.item() if isinstance(x,np.generic) else str(x)),encoding='utf-8')
            return True
        except Exception as error:
            self.status_label.setText('Export failed: '+str(error));return False
        
    def draw_metric_explanation(self, mask_np, ax, explanation_type):
        from core.phenotype_overlay import draw_metric_overlay
        draw_metric_overlay(mask_np, ax, explanation_type, self.scale_factor)

    def _export_phenotype_to_csv(self, file_path):
        """将表型数据导出为CSV格式"""
        try:
            with open(file_path, 'w', newline='', encoding='utf-8') as f:
                import csv
                writer = csv.writer(f)
                
                # 写入元数据
                writer.writerow(['Phenotype Data Export'])
                writer.writerow(['Export Time', time.strftime('%Y-%m-%d %H:%M:%S')])
                writer.writerow(['Scale Factor (px/μm)', self.scale_factor])
                writer.writerow([])
                
                # 写入汇总统计
                writer.writerow(['SUMMARY STATISTICS'])
                summary = self.phenotype_data['summary']
                
                if 'image_info' in summary:
                    writer.writerow(['Image Information'])
                    writer.writerow(['Width (px)', summary['image_info']['width_px']])
                    writer.writerow(['Height (px)', summary['image_info']['height_px']])
                    writer.writerow(['Area (mm²)', summary['image_info']['area_mm2']])
                    writer.writerow([])
                
                if 'counts' in summary:
                    writer.writerow(['Object Counts'])
                    writer.writerow(['Stomata', summary['counts']['stomata']])
                    writer.writerow(['Pavement Cells', summary['counts']['pavement_cells']])
                    writer.writerow(['Apertures', summary['counts']['apertures']])
                    writer.writerow(['Matched Pairs', summary['counts']['matched_pairs']])
                    writer.writerow([])
                
                if 'density_index' in summary:
                    writer.writerow(['Density and Index'])
                    writer.writerow(['Stomatal Density (stomata/mm²)', summary['density_index']['stomatal_density_per_mm2']])
                    writer.writerow(['Stomatal Index (%)', summary['density_index']['stomatal_index_percent']])
                    writer.writerow([])
                
                # 写入详细数据
                writer.writerow(['DETAILED PHENOTYPE DATA'])
                writer.writerow([])
                
                # 气孔数据
                if self.phenotype_data['stomata']:
                    writer.writerow(['STOMATA DATA'])
                    writer.writerow(['ID', 'Area (μm²)', 'Perimeter (μm)', 'Major Axis (μm)', 'Minor Axis (μm)', 
                                   'Aspect Ratio', 'Circularity', 'Feret Diameter (μm)', 'Convexity', 'Confidence'])
                    
                    for stomata in self.phenotype_data['stomata']:
                        writer.writerow([
                            stomata['id'],
                            f"{stomata['area_um2']:.2f}",
                            f"{stomata['perimeter_um']:.2f}",
                            f"{stomata['major_length_um']:.2f}",
                            f"{stomata['minor_length_um']:.2f}",
                            f"{stomata['aspect_ratio']:.2f}",
                            f"{stomata['circularity']:.3f}",
                            f"{stomata['feret_diameter_um']:.2f}",
                            f"{stomata['convexity']:.3f}",
                            f"{stomata['confidence']:.3f}"
                        ])
                    writer.writerow([])
                
                # 孔隙数据
                if self.phenotype_data['aperture']:
                    writer.writerow(['APERTURE DATA'])
                    writer.writerow(['ID', 'Area (μm²)', 'Perimeter (μm)', 'Width (μm)', 'Length (μm)', 
                                   'Circularity', 'Aperture Ratio', 'Confidence'])
                    
                    for aperture in self.phenotype_data['aperture']:
                        writer.writerow([
                            aperture['id'],
                            f"{aperture['area_um2']:.2f}",
                            f"{aperture['perimeter_um']:.2f}",
                            f"{aperture['major_length_um']:.2f}",
                            f"{aperture['minor_length_um']:.2f}",
                            f"{aperture['circularity']:.3f}",
                            f"{aperture['aperture_ratio']:.3f}",
                            f"{aperture['confidence']:.3f}"
                        ])
                    writer.writerow([])
                
                # 匹配对数据
                if self.phenotype_data['matched_pairs']:
                    writer.writerow(['STOMATA-APERTURE MATCHING'])
                    writer.writerow(['Stomata ID', 'Aperture ID', 'Overlap Ratio', 'Aperture Ratio', 
                                   'Stomata Area (μm²)', 'Aperture Area (μm²)'])
                    
                    for pair in self.phenotype_data['matched_pairs']:
                        writer.writerow([
                            pair['stomata_id'],
                            pair['aperture_id'],
                            f"{pair['overlap_ratio']:.3f}",
                            f"{pair['aperture_ratio']:.3f}",
                            f"{pair['stomata_area_um2']:.2f}",
                            f"{pair['aperture_area_um2']:.2f}"
                        ])
                
            return True
            
        except Exception as e:
            print(f"Error exporting to CSV: {e}")
            return False

    def _export_phenotype_to_excel(self, file_path):
        """将表型数据导出为Excel格式"""
        try:
            import pandas as pd
            
            # 创建DataFrame列表
            dfs = []
            
            # 1. 汇总统计
            summary_data = []
            summary = self.phenotype_data['summary']
            
            if 'image_info' in summary:
                summary_data.append(['Image Information', ''])
                summary_data.append(['Width (px)', summary['image_info']['width_px']])
                summary_data.append(['Height (px)', summary['image_info']['height_px']])
                summary_data.append(['Area (mm²)', summary['image_info']['area_mm2']])
                summary_data.append(['Scale Factor (px/μm)', summary['image_info']['scale_factor_px_per_um']])
                summary_data.append(['', ''])
            
            if 'counts' in summary:
                summary_data.append(['Object Counts', ''])
                summary_data.append(['Stomata', summary['counts']['stomata']])
                summary_data.append(['Pavement Cells', summary['counts']['pavement_cells']])
                summary_data.append(['Apertures', summary['counts']['apertures']])
                summary_data.append(['Matched Pairs', summary['counts']['matched_pairs']])
                summary_data.append(['', ''])
            
            if 'density_index' in summary:
                summary_data.append(['Density and Index', ''])
                summary_data.append(['Stomatal Density (stomata/mm²)', summary['density_index']['stomatal_density_per_mm2']])
                summary_data.append(['Stomatal Index (%)', summary['density_index']['stomatal_index_percent']])
                summary_data.append(['Pavement Cell Density (cells/mm²)', summary['density_index'].get('pavement_cell_density_per_mm2', 0)])
            
            df_summary = pd.DataFrame(summary_data, columns=['Parameter', 'Value'])
            dfs.append(('Summary', df_summary))
            
            # 2. 气孔数据
            if self.phenotype_data['stomata']:
                stomata_data = []
                for stomata in self.phenotype_data['stomata']:
                    stomata_data.append([
                        stomata['id'],
                        stomata['area_um2'],
                        stomata['perimeter_um'],
                        stomata['major_length_um'],
                        stomata['minor_length_um'],
                        stomata['aspect_ratio'],
                        stomata['circularity'],
                        stomata['feret_diameter_um'],
                        stomata['convexity'],
                        stomata['compactness'],
                        stomata['confidence']
                    ])
                
                df_stomata = pd.DataFrame(stomata_data, columns=[
                    'ID', 'Area (μm²)', 'Perimeter (μm)', 'Major Axis (μm)', 'Minor Axis (μm)',
                    'Aspect Ratio', 'Circularity', 'Feret Diameter (μm)', 'Convexity', 'Compactness', 'Confidence'
                ])
                dfs.append(('Stomata', df_stomata))
            
            # 3. 孔隙数据
            if self.phenotype_data['aperture']:
                aperture_data = []
                for aperture in self.phenotype_data['aperture']:
                    aperture_data.append([
                        aperture['id'],
                        aperture['area_um2'],
                        aperture['perimeter_um'],
                        aperture['major_length_um'],
                        aperture['minor_length_um'],
                        aperture['circularity'],
                        aperture['aperture_ratio'],
                        aperture['confidence']
                    ])
                
                df_aperture = pd.DataFrame(aperture_data, columns=[
                    'ID', 'Area (μm²)', 'Perimeter (μm)', 'Width (μm)', 'Length (μm)',
                    'Circularity', 'Aperture Ratio', 'Confidence'
                ])
                dfs.append(('Apertures', df_aperture))
            
            # 4. 匹配对数据
            if self.phenotype_data['matched_pairs']:
                pair_data = []
                for pair in self.phenotype_data['matched_pairs']:
                    pair_data.append([
                        pair['stomata_id'],
                        pair['aperture_id'],
                        pair['overlap_ratio'],
                        pair['aperture_ratio'],
                        pair['stomata_area_um2'],
                        pair['aperture_area_um2']
                    ])
                
                df_pairs = pd.DataFrame(pair_data, columns=[
                    'Stomata ID', 'Aperture ID', 'Overlap Ratio', 'Aperture Ratio',
                    'Stomata Area (μm²)', 'Aperture Area (μm²)'
                ])
                dfs.append(('Stomata-Aperture Pairs', df_pairs))
            
            # 写入Excel文件
            with pd.ExcelWriter(file_path, engine='openpyxl') as writer:
                for sheet_name, df in dfs:
                    df.to_excel(writer, sheet_name=sheet_name, index=False)
                    
                    # 调整列宽
                    worksheet = writer.sheets[sheet_name]
                    for column in worksheet.columns:
                        max_length = 0
                        column_letter = column[0].column_letter
                        for cell in column:
                            try:
                                if len(str(cell.value)) > max_length:
                                    max_length = len(str(cell.value))
                            except:
                                pass
                        adjusted_width = min(max_length + 2, 30)
                        worksheet.column_dimensions[column_letter].width = adjusted_width
            
            return True
            
        except Exception as e:
            print(f"Error exporting to Excel: {e}")
            return False

    def on_label_size_change(self, value):
        """处理标签字体大小变化"""
        self.label_font_size = value
        self.font_size_label.setText(f"{value}px")
        self.update_display()

    def display_fov_multi_prompt_results(self, mode='stomata'):
        """显示大视场多提示分析结果"""
        if self.current_image_array is None:
            return
        
        # 清空画布
        self.canvas.ax.cla()
        self.canvas.ax.imshow(self.current_image_array)
        self.canvas.ax.axis('off')
        
        # 清空之前的标注
        self.canvas.instance_annotations = []
        self.canvas.instance_boxes_patches = []
        
        # 获取当前模式的结果
        if mode not in self.fov_multi_prompt_results or not self.fov_multi_prompt_results[mode]['masks']:
            # 如果没有结果，检查是否有合并结果
            if self.fov_merged_results and mode in self.fov_merged_results:
                self._display_fov_merged_results(mode)
            else:
                self.status_label.setText(f"⚠️ No {mode} results found for FOV analysis")
                self.canvas.draw_idle()
            return
        
        results = self.fov_multi_prompt_results[mode]
        
        # 新增：定义metric变量
        selected_metric = self.metric_vis_combo.sourceCurrentText() if hasattr(self, 'metric_vis_combo') else "None"
        metric_col = self.metric_map.get(selected_metric, None) if selected_metric != "None" else None
        
        # 获取phenotypes并确保为DataFrame
        phenotypes = results.get('phenotypes', [])
        if isinstance(phenotypes, list) and phenotypes:
            # 如果是列表，假设每个元素是dict，转换为DF
            phenotype_df = pd.DataFrame(phenotypes)
        else:
            phenotype_df = pd.DataFrame(phenotypes) if not isinstance(phenotypes, pd.DataFrame) else phenotypes
        
        # 确定置信度阈值
        confidence_threshold = 0.5
        if hasattr(self, 'confidence_slider'):
            confidence_threshold = self.confidence_slider.value() / 100.0
        
        img_h, img_w = self.current_image_array.shape[:2]
        mask_overlay = np.zeros((img_h, img_w, 4), dtype=np.float32)
        visible_count = 0
        
        # 根据模式选择颜色起始索引
        color_start_map = {
            'stomata': 0,
            'pavement': 43,
            'aperture': 86
        }
        color_start = color_start_map.get(mode, 0)
        
        # 显示掩码
        for i, mask_np in enumerate(results['masks']):
            score = results['confidences'][i] if i < len(results['confidences']) else 0.0
            if score < confidence_threshold:
                continue
            
            if not np.any(mask_np > 0.5):continue
            visible_count += 1
            color_idx = (color_start + i) % len(self.COLORS)
            color_rgb = self.COLORS[color_idx]
            
            binary_mask = mask_np > 0.5
            mask_overlay[binary_mask, :3] = color_rgb
            mask_overlay[binary_mask, 3] = 0.5
            
            # 显示锚框
            if hasattr(self, 'show_boxes_checkbox') and self.show_boxes_checkbox.isChecked():
                if i < len(results['boxes']):
                    box = results['boxes'][i]
                    if len(box) >= 4:
                        x0, y0, x1, y1 = box[:4]
                        w = x1 - x0
                        h = y1 - y0
                        rect = Rectangle(
                            (x0, y0), w, h,
                            edgecolor=color_rgb,
                            facecolor='none',
                            linewidth=1.8,
                            linestyle='--'
                        )
                        self.canvas.ax.add_patch(rect)
                        self.canvas.instance_boxes_patches.append(rect)
            
            # 添加标签
            if hasattr(self, 'show_labels_combo'):
                label_mode = self.show_labels_combo.currentIndex()
                if label_mode != 2:  # 非隐藏标签模式
                    # 计算中心点
                    ys, xs = np.where(binary_mask)
                    if len(xs) > 0 and len(ys) > 0:
                        center_x = np.mean(xs)
                        center_y = np.mean(ys)
                        
                        # 构建标签文本
                        prefix_map = {
                            'stomata': 'S',
                            'pavement': 'P',
                            'aperture': 'A'
                        }
                        prefix = prefix_map.get(mode, '')
                        label_text = f"{prefix}#{i+1}"
                        
                        if label_mode == 1:  # 显示面积
                            area_px = np.sum(binary_mask)
                            area_um2 = area_px / (self.scale_factor ** 2)
                            label_text += f"\n{area_um2:.1f}μm²"

                        # 追加所选 metric 值
                        if metric_col and not phenotype_df.empty:
                            metric_value = self._metric_row(phenotype_df,i+1).get(metric_col)
                            if metric_value is not None and not pd.isna(metric_value):
                                label_text += f"\n{selected_metric.split()[0]}: {metric_value:.2f}"
                            else:
                                label_text += f"\n{selected_metric.split()[0]}: N/A"
                        
                        if hasattr(self, 'show_boxes_checkbox') and self.show_boxes_checkbox.isChecked():
                            label_text += f"\n{score:.2f}"
                        
                        # 添加标签到画布
                        annotation = self.canvas.ax.text(
                            center_x, center_y, label_text,
                            color='white',
                            fontsize=self.label_font_size,
                            fontweight='bold',
                            ha='center',
                            va='center',
                            bbox=dict(boxstyle='round,pad=0.4', facecolor=color_rgb, alpha=0.8)
                        )
                        self.canvas.instance_annotations.append(annotation)
        
        # 叠加掩码
        if visible_count > 0:
            self.canvas.ax.imshow(mask_overlay, alpha=mask_overlay[..., 3])
            self.status_label.setText(f"✅ FOV {mode}: {visible_count} instances (threshold ≥ {confidence_threshold:.2f})")
        else:
            self.status_label.setText(f"⚠️ No {mode} instances above threshold ({confidence_threshold:.2f})")
        
        self.canvas.draw_idle()
    
    def _display_fov_merged_results(self, mode):
        """显示大视场合并结果"""
        if not self.fov_merged_results or mode not in self.fov_merged_results:
            return
        
        results = self.fov_merged_results[mode]
        
        # 新增：定义metric变量
        selected_metric = self.metric_vis_combo.sourceCurrentText() if hasattr(self, 'metric_vis_combo') else "None"
        metric_col = self.metric_map.get(selected_metric, None) if selected_metric != "None" else None
        
        # 获取phenotypes并确保为DataFrame
        phenotypes = results.get('phenotypes', [])
        if isinstance(phenotypes, list) and phenotypes:
            phenotype_df = pd.DataFrame(phenotypes)
        else:
            phenotype_df = pd.DataFrame(phenotypes) if not isinstance(phenotypes, pd.DataFrame) else phenotypes
        
        # 确定置信度阈值
        confidence_threshold = 0.5
        if hasattr(self, 'confidence_slider'):
            confidence_threshold = self.confidence_slider.value() / 100.0
        
        img_h, img_w = self.current_image_array.shape[:2]
        mask_overlay = np.zeros((img_h, img_w, 4), dtype=np.float32)
        visible_count = 0
        
        # 根据模式选择颜色起始索引
        color_start_map = {
            'stomata': 0,
            'pavement': 43,
            'aperture': 86
        }
        color_start = color_start_map.get(mode, 0)
        
        # 显示合并后的掩码
        for i, mask_np in enumerate(results.get('masks', [])):
            # 合并结果可能没有置信度，全部显示
            binary_mask = mask_np > 0.5
            if not binary_mask.any():
                continue
            
            if not np.any(mask_np > 0.5):continue
            visible_count += 1
            color_idx = (color_start + i) % len(self.COLORS)
            color_rgb = self.COLORS[color_idx]
            
            mask_overlay[binary_mask, :3] = color_rgb
            mask_overlay[binary_mask, 3] = 0.5
            
            # 添加标签
            if hasattr(self, 'show_labels_combo'):
                label_mode = self.show_labels_combo.currentIndex()
                if label_mode != 2:
                    ys, xs = np.where(binary_mask)
                    if len(xs) > 0 and len(ys) > 0:
                        center_x = np.mean(xs)
                        center_y = np.mean(ys)
                        
                        prefix_map = {
                            'stomata': 'FS',  # FOV Stomata
                            'pavement': 'FP',  # FOV Pavement
                            'aperture': 'FA'   # FOV Aperture
                        }
                        prefix = prefix_map.get(mode, '')
                        label_text = f"{prefix}#{i+1}"
                        
                        if label_mode == 1:
                            area_px = np.sum(binary_mask)
                            area_um2 = area_px / (self.scale_factor ** 2)
                            label_text += f"\n{area_um2:.1f}μm²"

                        # 追加所选 metric 值
                        if metric_col and not phenotype_df.empty:
                            metric_value = self._metric_row(phenotype_df,i+1).get(metric_col)
                            if metric_value is not None and not pd.isna(metric_value):
                                label_text += f"\n{selected_metric.split()[0]}: {metric_value:.2f}"
                            else:
                                label_text += f"\n{selected_metric.split()[0]}: N/A"
                        
                        annotation = self.canvas.ax.text(
                            center_x, center_y, label_text,
                            color='white',
                            fontsize=self.label_font_size,
                            fontweight='bold',
                            ha='center',
                            va='center',
                            bbox=dict(boxstyle='round,pad=0.4', facecolor=color_rgb, alpha=0.8)
                        )
                        self.canvas.instance_annotations.append(annotation)
        
        if visible_count > 0:
            self.canvas.ax.imshow(mask_overlay, alpha=mask_overlay[..., 3])
            self.status_label.setText(f"✅ Merged FOV {mode}: {visible_count} instances")
        
        self.canvas.draw_idle()

    def update_fov_multi_prompt_status(self):
        """更新大视场多提示分析按钮状态"""
        # 先检查按钮是否存在，如果不存在就直接返回
        if not hasattr(self, 'process_fov_multi_btn') or self.process_fov_multi_btn is None:
            return
        
        # 检查是否有大视场图像和模型
        has_fov_image = self.current_image_array is not None
        has_model = self.sam3_manager.processor is not None
        
        # 启用FOV多提示处理按钮
        self.process_fov_multi_btn.setEnabled(has_fov_image and has_model)
        
        # 检查是否有处理结果
        has_results = any(
            len(self.fov_multi_prompt_results[mode]['masks']) > 0 
            for mode in ['stomata', 'pavement', 'aperture']
        )
        
        # 启用合并按钮
        if hasattr(self, 'merge_fov_multi_btn') and self.merge_fov_multi_btn is not None:
            self.merge_fov_multi_btn.setEnabled(has_results)
        
        # 启用显示按钮
        # 检查 stomata 按钮
        if hasattr(self, 'show_fov_stomata_btn') and self.show_fov_stomata_btn is not None:
            has_stomata_results = len(self.fov_multi_prompt_results['stomata']['masks']) > 0
            has_stomata_merged = self.fov_merged_results is not None and 'stomata' in self.fov_merged_results
            self.show_fov_stomata_btn.setEnabled(has_stomata_results or has_stomata_merged)
        
        # 检查 pavement 按钮
        if hasattr(self, 'show_fov_pavement_btn') and self.show_fov_pavement_btn is not None:
            has_pavement_results = len(self.fov_multi_prompt_results['pavement']['masks']) > 0
            has_pavement_merged = self.fov_merged_results is not None and 'pavement' in self.fov_merged_results
            self.show_fov_pavement_btn.setEnabled(has_pavement_results or has_pavement_merged)
        
        # 检查 aperture 按钮
        if hasattr(self, 'show_fov_aperture_btn') and self.show_fov_aperture_btn is not None:
            has_aperture_results = len(self.fov_multi_prompt_results['aperture']['masks']) > 0
            has_aperture_merged = self.fov_merged_results is not None and 'aperture' in self.fov_merged_results
            self.show_fov_aperture_btn.setEnabled(has_aperture_results or has_aperture_merged)
        
        # 启用导出按钮
        has_any_results = has_results or (self.fov_merged_results is not None)
        if hasattr(self, 'export_fov_comprehensive_btn') and self.export_fov_comprehensive_btn is not None:
            self.export_fov_comprehensive_btn.setEnabled(has_any_results)

    def clear_fov_multi_prompt_results(self):
        """清空大视场多提示分析结果"""
        for mode in ['stomata', 'pavement', 'aperture']:
            self.fov_multi_prompt_results[mode] = {
                'masks': [], 
                'boxes': [], 
                'confidences': [], 
                'phenotypes': []
            }
        self.fov_merged_results = None
        self.fov_current_mode = 'stomata'
        
        # 延迟更新按钮状态，确保UI已经更新
        from PyQt5.QtCore import QTimer
        QTimer.singleShot(0, self.update_fov_multi_prompt_status)
        
        # 如果当前正在显示FOV图像，更新显示
        if self.current_image_array is not None:
            self.update_display()


# Compatibility for source integrations using the previous application class.
SAM3SegmentationApp = EpiReasonerApp
