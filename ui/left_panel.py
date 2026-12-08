# file: left_panel.py - Beautified with Scientific UI Palette and Fixed Layouts
from PyQt5.QtWidgets import QVBoxLayout, QSlider, QButtonGroup, QFrame, QScrollArea, QHBoxLayout, QSizePolicy, QSpinBox, QSplitter, QStackedWidget
from ui.localized_widgets import QWidget, QLabel, QPushButton, QLineEdit, QRadioButton, QComboBox, QCheckBox, QGroupBox, QTabWidget
from PyQt5.QtCore import Qt, pyqtSignal
from ui.controls import NoWheelComboBox as QComboBox

def create_left_panel(parent):
    content_widget = QWidget()
    content_widget.setObjectName("leftPanelContent")
    content_widget.setMinimumWidth(440)
    content_widget.setMaximumWidth(560)
    content_widget.setStyleSheet('background-color: #f8fafc;')
    main_layout = QVBoxLayout(content_widget)
    main_layout.setSpacing(8)
    main_layout.setContentsMargins(0, 0, 0, 0)
    top_area = create_global_area(parent)
    main_layout.addWidget(top_area)
    # Keep status visible; move model controls into their own navigable page.
    top_area.layout().removeWidget(parent.vision_model_group)
    navigation = QHBoxLayout()
    navigation.setContentsMargins(20, 0, 20, 0)
    navigation.addWidget(QLabel('Workspace'))
    parent.sidebar_section_combo = QComboBox()
    parent.sidebar_section_combo.setObjectName('sidebarSection')
    parent.sidebar_section_combo.setStyleSheet(get_combobox_style())
    parent.sidebar_section_combo.addItems(['Setup & Calibration', 'Segmentation', 'Phenotypes', 'Display'])
    navigation.addWidget(parent.sidebar_section_combo, 1)
    main_layout.addLayout(navigation)
    parent.sidebar_stack = QStackedWidget()
    from ui.evidence_panel import create_evidence_panel
    from ui.workspace_measurements import create_scale_configuration, create_measurement_panel
    setup_page = QWidget()
    setup_layout = QVBoxLayout(setup_page)
    setup_layout.setContentsMargins(12, 0, 12, 12)
    setup_layout.setSpacing(12)
    setup_layout.addWidget(parent.vision_model_group)
    setup_layout.addWidget(create_scale_configuration(parent))
    from ui.review_panel import create_project_panel, create_review_panel
    setup_layout.addWidget(create_project_panel(parent))
    phenotype_page = create_evidence_panel(parent)
    phenotype_page.layout().insertWidget(1, create_measurement_panel(parent))
    for page in [setup_page, create_task_tabs_area(parent),
                 phenotype_page, create_view_area(parent)]:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        wrapper = QWidget()
        page_layout = QVBoxLayout(wrapper)
        page_layout.setContentsMargins(0, 0, 0, 0)
        page_layout.addWidget(page)
        page_layout.addStretch()
        scroll.setWidget(wrapper)
        parent.sidebar_stack.addWidget(scroll)
    parent.sidebar_section_combo.currentIndexChanged.connect(parent.sidebar_stack.setCurrentIndex)
    main_layout.addWidget(parent.sidebar_stack, 1)
    return content_widget

def create_global_area(parent):
    """创建顶部全局区域 - 已添加状态栏和高亮浏览按钮"""
    global_widget = QWidget()
    global_widget.setObjectName("globalArea")
    global_layout = QVBoxLayout(global_widget)
    global_layout.setSpacing(12) 
    global_layout.setContentsMargins(20, 16, 20, 16) 
    
    # Title
    title_label = QLabel("👁️ EpiVision Console")
    title_label.setAlignment(Qt.AlignCenter)
    title_label.setStyleSheet("""
        QLabel {
            font-family: 'Segoe UI', sans-serif;
            font-size: 20px;
            font-weight: 800;
            color: #0f172a;
            padding: 4px 0;
            margin-bottom: 4px;
        }
    """)
    global_layout.addWidget(title_label)
    
    # Status card (Global System Status)
    status_card = QWidget()
    status_card.setProperty("class", "statusCard")
    status_card.setStyleSheet("""
        QWidget[class="statusCard"] {
            background-color: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 10px;
            margin-bottom: 4px;
        }
    """)
    status_layout = QVBoxLayout(status_card)
    status_layout.setContentsMargins(16, 16, 16, 16)
    status_layout.setSpacing(8)
    
    status_header = QLabel("📈 System Status")
    status_header.setStyleSheet("""
        QLabel {
            font-weight: 700;
            color: #475569;
            font-size: 14px;
            margin-bottom: 2px;
        }
    """)
    status_layout.addWidget(status_header)
    
    # Global Status Label
    parent.status_label = QLabel("🔵 Ready. Please load model and image to begin.")
    parent.status_label.setObjectName("statusLabel")
    parent.status_label.setWordWrap(True)
    parent.status_label.setMinimumHeight(45)
    parent.status_label.setStyleSheet("""
        QLabel {
            font-size: 13px;
            color: #334155;
            padding: 8px 12px;
            background-color: #f1f5f9;
            border-left: 4px solid #4f46e5; /* Indigo accent */
            border-radius: 6px;
            font-weight: 500;
        }
    """)
    status_layout.addWidget(parent.status_label)
    global_layout.addWidget(status_card)
    
    # ==================== Model Setup Section (Updated) ====================
    model_group = QGroupBox("🛠️ Model Setup")
    parent.vision_model_group = model_group
    model_group.setStyleSheet(get_groupbox_style())
    model_layout = QVBoxLayout(model_group)
    model_layout.setSpacing(12) # 增加一点间距
    model_layout.setContentsMargins(16, 20, 16, 16)
    
    # Model path input
    parent.model_path_input = QLineEdit()
    parent.model_path_input.setPlaceholderText('Optional: Custom model path...')
    parent.model_path_input.setStyleSheet(get_input_style())
    model_layout.addWidget(parent.model_path_input)
    
    # Model buttons
    model_btn_layout = QHBoxLayout()
    model_btn_layout.setSpacing(10)
    
    parent.browse_model_btn = QPushButton("📂 Browse")
    parent.browse_model_btn.clicked.connect(parent.on_browse_model)
    parent.browse_model_btn.setStyleSheet(get_button_style("browse"))
    model_btn_layout.addWidget(parent.browse_model_btn)
    
    parent.load_model_btn = QPushButton("🔌 Load Model")
    parent.load_model_btn.setObjectName("loadModelBtn")
    parent.load_model_btn.clicked.connect(parent.on_load_model)
    parent.load_model_btn.setStyleSheet(get_button_style("primary"))
    model_btn_layout.addWidget(parent.load_model_btn)
    
    parent.unload_model_btn = QPushButton("🗑️ Unload")
    parent.unload_model_btn.setObjectName("unloadModelBtn")
    parent.unload_model_btn.clicked.connect(parent.sam3_manager.unload_sam3_model)
    parent.unload_model_btn.setEnabled(False)
    parent.unload_model_btn.setStyleSheet(get_button_style("danger"))
    model_btn_layout.addWidget(parent.unload_model_btn)
    
    model_layout.addLayout(model_btn_layout)

    # SAM3 模型状态指示器 (与右侧保持一致)
    parent.sam_status_label = QLabel("🟡 EpiVision Status: Model Not Loaded")
    parent.sam_status_label.setStyleSheet("""
        QLabel {
            font-size: 13px;
            color: #b45309; /* Dark Amber text */
            padding: 8px 12px;
            background-color: #fefce8; /* Light Yellow bg */
            border-left: 4px solid #f59e0b; /* Amber accent */
            border-radius: 6px;
            font-weight: 600;
        }
    """)
    model_layout.addWidget(parent.sam_status_label)

    global_layout.addWidget(model_group)
    
    return global_widget

def create_task_tabs_area(parent):
    """
    创建中部任务标签页区域
    """
    tabs_widget = QWidget()
    tabs_widget.setObjectName("tabsArea")
    tabs_layout = QVBoxLayout(tabs_widget)
    tabs_layout.setSpacing(0)
    tabs_layout.setContentsMargins(0, 0, 0, 0)
    from ui.review_panel import create_review_panel
    tabs_layout.addWidget(create_review_panel(parent))
    
    # Create tab widget
    parent.task_tabs = QTabWidget()
    parent.task_tabs.setObjectName("taskTabs")
    
    tab_bar = parent.task_tabs.tabBar()
    tab_bar.setDocumentMode(True)
    tab_bar.setDrawBase(False)
    tab_bar.setExpanding(True)
    
    # 关键优化：修改 margins 为 12px 0px，使 Tab 内容与 Global/View 区域左右对齐
    parent.task_tabs.setStyleSheet("""
        QTabWidget::pane {
            border: none;
            border-top: 1px solid #e2e8f0;
            border-radius: 0px;
            margin: 12px 0px; /* 移除左右外边距 */
            background-color: #f8fafc;
        }
        QTabBar::tab {
            height: 42px; 
            margin: 0px;
            border-bottom: 2px solid #e2e8f0;
            background-color: #f8fafc;
            color: #64748b;
            font-weight: 600;
            font-size: 13px;
        }
        QTabBar::tab:selected {
            background-color: #f8fafc; /* 背景与页面一致 */
            color: #4f46e5; /* Indigo */
            border-bottom: 3px solid #4f46e5;
        }
        QTabBar::tab:hover:!selected {
            background-color: #f1f5f9;
            color: #475569;
        }
    """)
    
    parent.task_tabs.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
    
    # Tab 1: Standard Analysis
    tab1 = create_standard_tab(parent)
    parent.task_tabs.addTab(tab1, "🎯 Standard")
    
    # Tab 2: Batch Processing
    tab2 = create_batch_tab(parent)
    parent.task_tabs.addTab(tab2, "📁 Batch")
    
    # Tab 3: Large FOV
    tab3 = create_large_fov_tab(parent)
    parent.task_tabs.addTab(tab3, "🌍 Large FOV")
    
    tabs_layout.addWidget(parent.task_tabs)
    from ui.cleanup_panel import create_cleanup_panel
    tabs_layout.insertWidget(0, create_cleanup_panel(parent))
    
    return tabs_widget

def create_standard_tab(parent):
    """创建标准分析标签页"""
    tab_widget = QWidget()
    tab_layout = QVBoxLayout(tab_widget)
    tab_layout.setSpacing(0)
    tab_layout.setContentsMargins(0, 0, 0, 0)
    
    # 创建内容部件
    content_widget = QWidget()
    # 保持与 Global 和 View 区域一致的边距
    content_layout = QVBoxLayout(content_widget)
    content_layout.setSpacing(16) 
    content_layout.setContentsMargins(20, 16, 20, 16)
    
    # Image upload section
    upload_group = QGroupBox("📤 Image Upload")
    upload_group.setStyleSheet(get_groupbox_style())
    upload_layout = QVBoxLayout(upload_group)
    upload_layout.setSpacing(12)
    upload_layout.setContentsMargins(16, 20, 16, 16)
    
    upload_btn_layout = QHBoxLayout()
    
    parent.upload_btn = QPushButton("📤 Upload Single Image")
    parent.upload_btn.setObjectName("uploadBtn")
    parent.upload_btn.clicked.connect(parent.segmentation_manager.on_upload_image)
    parent.upload_btn.setStyleSheet(get_button_style("primary", full_width=True))
    upload_btn_layout.addWidget(parent.upload_btn)
    
    upload_layout.addLayout(upload_btn_layout)
    content_layout.addWidget(upload_group)
    
    # Prompt mode selection
    mode_group = QGroupBox("💡 Prompt Mode")
    mode_group.setStyleSheet(get_groupbox_style())
    mode_layout = QVBoxLayout(mode_group)
    mode_layout.setSpacing(12)
    mode_layout.setContentsMargins(16, 20, 16, 16)
    
    mode_radio_layout = QHBoxLayout()
    mode_radio_layout.setSpacing(16)
    
    parent.prompt_mode_group = QButtonGroup()
    
    # Radio Button Style
    radio_style = """
        QRadioButton {
            font-weight: 600;
            color: #475569;
            font-size: 13px;
            padding: 8px 12px;
            border: 1px solid #cbd5e1;
            border-radius: 6px;
            background-color: white;
        }
        QRadioButton:hover {
            border-color: #94a3b8;
            background-color: #f8fafc;
        }
        QRadioButton::indicator {
            width: 16px;
            height: 16px;
        }
        QRadioButton::indicator:checked {
            background-color: #4f46e5;
            border: 3px solid white; 
            outline: 1px solid #4f46e5;
            border-radius: 8px;
        }
    """
    
    # Text Prompt Radio
    parent.text_mode_radio = QRadioButton("⌨️ Text Prompt")
    parent.text_mode_radio.setChecked(True)
    parent.text_mode_radio.setStyleSheet(radio_style)
    parent.text_mode_radio.toggled.connect(parent.on_prompt_mode_change)
    
    # Box Prompt Radio
    parent.box_mode_radio = QRadioButton("🖱️ Box Prompt")
    parent.box_mode_radio.setStyleSheet(radio_style)
    parent.box_mode_radio.toggled.connect(parent.on_prompt_mode_change)
    
    parent.prompt_mode_group.addButton(parent.text_mode_radio)
    parent.prompt_mode_group.addButton(parent.box_mode_radio)
    
    mode_radio_layout.addWidget(parent.text_mode_radio)
    mode_radio_layout.addWidget(parent.box_mode_radio)
    mode_layout.addLayout(mode_radio_layout)
    
    # Text prompt group
    parent.text_prompt_group = QWidget()
    text_layout = QVBoxLayout(parent.text_prompt_group)
    text_layout.setSpacing(12)
    text_layout.setContentsMargins(0, 4, 0, 0)
    
    # Preset templates
    preset_group = QGroupBox("📝 Preset Templates")
    preset_group.setCheckable(True)
    preset_group.setChecked(False)
    preset_group.setStyleSheet("""
        QGroupBox {
            font-weight: 600;
            font-size: 13px;
            color: #64748b;
            border: 1px dashed #cbd5e1;
            border-radius: 6px;
            margin-top: 8px;
            padding-top: 12px;
        }
        QGroupBox::title {
            subcontrol-origin: margin;
            left: 10px;
            padding: 0 4px;
        }
    """)
    preset_layout = QVBoxLayout(preset_group)
    preset_layout.setSpacing(8)
    preset_layout.setContentsMargins(12, 16, 12, 12)
    
    presets = ["🥯 Stomata", "🧩 Pavement Cells", "🕳️ Stomatal Aperture"]
    preset_to_text = {
        "🥯 Stomata": "stoma",
        "🧩 Pavement Cells": "pavement-cell",
        "🕳️ Stomatal Aperture": "area"
    }
    
    for preset in presets:
        btn = QPushButton(preset)
        btn.clicked.connect(
            lambda checked, p=preset: parent.text_input.setText(preset_to_text.get(p, ""))
        )
        btn.setStyleSheet(get_button_style("outline", small=True))
        preset_layout.addWidget(btn)
    
    text_layout.addWidget(preset_group)
    
    # Text input area
    text_input_layout = QHBoxLayout()
    text_input_layout.setSpacing(10)
    
    parent.text_input = QLineEdit()
    parent.text_input.setPlaceholderText('Enter text prompt...')
    parent.text_input.returnPressed.connect(parent.segmentation_manager.on_text_prompt)
    parent.text_input.setStyleSheet(get_input_style())
    text_input_layout.addWidget(parent.text_input)
    
    parent.segment_btn = QPushButton("🎯 Segment")
    parent.segment_btn.setObjectName("segmentBtn")
    parent.segment_btn.clicked.connect(parent.segmentation_manager.on_text_prompt)
    parent.segment_btn.setStyleSheet(get_button_style("action"))
    text_input_layout.addWidget(parent.segment_btn)
    
    text_layout.addLayout(text_input_layout)
    mode_layout.addWidget(parent.text_prompt_group)
    
    # Box prompt group
    parent.box_prompt_group = QWidget()
    box_layout = QVBoxLayout(parent.box_prompt_group)
    box_layout.setSpacing(14)
    box_layout.setContentsMargins(0, 10, 0, 0)
    
    # 启用绘图复选框
    parent.enable_drawing_checkbox = QCheckBox("🖱️ Enable Box Drawing Tool")
    parent.enable_drawing_checkbox.stateChanged.connect(parent.on_enable_drawing_change)
    parent.enable_drawing_checkbox.setStyleSheet(get_checkbox_style())
    box_layout.addWidget(parent.enable_drawing_checkbox)
    
    # Box mode section
    box_mode_section = QWidget()
    box_mode_section_layout = QVBoxLayout(box_mode_section)
    box_mode_section_layout.setSpacing(10)
    box_mode_section_layout.setContentsMargins(0, 0, 0, 0)
    
    box_mode_label = QLabel("📦 Box Selection Mode:")
    box_mode_label.setStyleSheet("""
        QLabel {
            font-weight: 600;
            color: #334155;
            font-size: 13px;
            margin-bottom: 2px;
        }
    """)
    box_mode_section_layout.addWidget(box_mode_label)
    
    # Include mode radio button
    parent.positive_radio = QRadioButton("➕ INCLUDE - Select objects inside")
    parent.positive_radio.setChecked(True)
    parent.positive_radio.setStyleSheet("""
        QRadioButton {
            font-weight: 600;
            color: #059669; /* Emerald */
            font-size: 13px;
            padding: 10px 14px;
            border: 1px solid #a7f3d0;
            border-radius: 8px;
            background-color: #f0fdf4;
        }
        QRadioButton:hover {
            border-color: #10b981;
            background-color: #dcfce7;
        }
        QRadioButton::indicator:checked {
            background-color: #059669; border: 3px solid #f0fdf4; outline: 1px solid #059669;
        }
    """)
    parent.positive_radio.toggled.connect(parent.on_box_mode_change)
    box_mode_section_layout.addWidget(parent.positive_radio)
    
    # Exclude mode radio button
    parent.negative_radio = QRadioButton("➖ EXCLUDE - Remove objects inside")
    parent.negative_radio.setStyleSheet("""
        QRadioButton {
            font-weight: 600;
            color: #be123c; /* Rose */
            font-size: 13px;
            padding: 10px 14px;
            border: 1px solid #fecdd3;
            border-radius: 8px;
            background-color: #fff1f2;
        }
        QRadioButton:hover {
            border-color: #fb7185;
            background-color: #ffe4e6;
        }
        QRadioButton::indicator:checked {
            background-color: #be123c; border: 3px solid #fff1f2; outline: 1px solid #be123c;
        }
    """)
    parent.negative_radio.toggled.connect(parent.on_box_mode_change)
    box_mode_section_layout.addWidget(parent.negative_radio)
    
    parent.box_mode_group = QButtonGroup()
    parent.box_mode_group.addButton(parent.positive_radio)
    parent.box_mode_group.addButton(parent.negative_radio)
    
    box_layout.addWidget(box_mode_section)
    
    parent.box_segment_btn = QPushButton("🎯 Segment with Box")
    parent.box_segment_btn.setObjectName("boxSegmentBtn")
    parent.box_segment_btn.clicked.connect(parent.segmentation_manager.box_segment)
    parent.box_segment_btn.setStyleSheet(get_button_style("success", full_width=True))
    box_layout.addWidget(parent.box_segment_btn)
    
    mode_layout.addWidget(parent.box_prompt_group)
    parent.box_prompt_group.setVisible(False)
    
    content_layout.addWidget(mode_group)
    
    # Multi-prompt phenotype analysis
    multi_group = QGroupBox("🔬 Multi-Prompt Analysis")
    multi_group.setStyleSheet(get_groupbox_style())
    multi_layout = QVBoxLayout(multi_group)
    multi_layout.setSpacing(12)
    multi_layout.setContentsMargins(16, 20, 16, 16)
    
    parent.multi_prompt_btn = QPushButton("🔄 Analyze All Phenotypes")
    parent.multi_prompt_btn.setObjectName("multiPromptBtn")
    parent.multi_prompt_btn.clicked.connect(parent.segmentation_manager.on_multi_prompt_segmentation)
    parent.multi_prompt_btn.setStyleSheet(get_button_style("special", full_width=True))
    multi_layout.addWidget(parent.multi_prompt_btn)
    
    # Result display buttons
    result_layout = QHBoxLayout()
    result_layout.setSpacing(8)
    
    parent.show_stomata_btn = QPushButton("🥯 Stomata")
    parent.show_stomata_btn.setObjectName("showStomataBtn")
    parent.show_stomata_btn.clicked.connect(parent.segmentation_manager.display_stomata_results)
    parent.show_stomata_btn.setEnabled(False)
    parent.show_stomata_btn.setStyleSheet(get_button_style("info", small=True))
    result_layout.addWidget(parent.show_stomata_btn)
    
    parent.show_pavement_btn = QPushButton("🧩 Pavement")
    parent.show_pavement_btn.setObjectName("showPavementBtn")
    parent.show_pavement_btn.clicked.connect(parent.segmentation_manager.display_pavement_cell_results)
    parent.show_pavement_btn.setEnabled(False)
    parent.show_pavement_btn.setStyleSheet(get_button_style("success", small=True))
    result_layout.addWidget(parent.show_pavement_btn)
    
    parent.show_aperture_btn = QPushButton("🕳️ Aperture")
    parent.show_aperture_btn.setObjectName("showApertureBtn")
    parent.show_aperture_btn.clicked.connect(parent.segmentation_manager.display_aperture_results)
    parent.show_aperture_btn.setEnabled(False)
    parent.show_aperture_btn.setStyleSheet(get_button_style("secondary", small=True))
    result_layout.addWidget(parent.show_aperture_btn)
    
    multi_layout.addLayout(result_layout)
    content_layout.addWidget(multi_group)
    
    # Confidence threshold
    confidence_group = QGroupBox("📊 Confidence Settings")
    confidence_group.setStyleSheet(get_groupbox_style())
    confidence_layout = QVBoxLayout(confidence_group)
    confidence_layout.setSpacing(10)
    confidence_layout.setContentsMargins(16, 20, 16, 16)
    
    confidence_display_layout = QHBoxLayout()
    confidence_value_label = QLabel("Threshold:")
    confidence_value_label.setStyleSheet("font-weight: 600; color: #475569; font-size: 13px;")
    confidence_display_layout.addWidget(confidence_value_label)
    
    parent.confidence_label = QLabel("0.50")
    parent.confidence_label.setStyleSheet("font-weight: 700; color: #4f46e5; font-size: 14px;")
    confidence_display_layout.addWidget(parent.confidence_label)
    confidence_display_layout.addStretch()
    confidence_layout.addLayout(confidence_display_layout)
    
    parent.confidence_slider = QSlider(Qt.Horizontal)
    parent.confidence_slider.setMinimum(0)
    parent.confidence_slider.setMaximum(100)
    parent.confidence_slider.setValue(50)
    parent.confidence_slider.valueChanged.connect(parent.segmentation_manager.on_confidence_change)
    parent.confidence_slider.setStyleSheet(get_slider_style("#4f46e5"))
    confidence_layout.addWidget(parent.confidence_slider)
    content_layout.addWidget(confidence_group)
    
    # Action buttons
    action_group = QGroupBox("🛠️ Actions")
    action_group.setStyleSheet(get_groupbox_style())
    action_layout = QVBoxLayout(action_group)
    action_layout.setSpacing(12)
    action_layout.setContentsMargins(16, 20, 16, 16)
    
    action_btn_layout = QHBoxLayout()
    action_btn_layout.setSpacing(10)
    
    parent.clear_btn = QPushButton("♻️ Reset")
    parent.clear_btn.setObjectName("clearBtn")
    parent.clear_btn.clicked.connect(parent.segmentation_manager.on_clear_prompts)
    parent.clear_btn.setStyleSheet(get_button_style("secondary"))
    action_btn_layout.addWidget(parent.clear_btn)
    
    parent.clear_all_btn = QPushButton("🗑️ Clear All")
    parent.clear_all_btn.setObjectName("clearAllBtn")
    parent.clear_all_btn.clicked.connect(parent.segmentation_manager.on_clear_all)
    parent.clear_all_btn.setStyleSheet(get_button_style("danger"))
    action_btn_layout.addWidget(parent.clear_all_btn)
    
    action_layout.addLayout(action_btn_layout)
    content_layout.addWidget(action_group)
    
    content_widget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
    tab_layout.addWidget(content_widget)
    
    return tab_widget

def create_batch_tab(parent):
    """批量处理标签页"""
    tab_widget = QWidget()
    tab_layout = QVBoxLayout(tab_widget)
    tab_layout.setSpacing(0)
    tab_layout.setContentsMargins(0, 0, 0, 0)
    
    content_widget = QWidget()
    layout = QVBoxLayout(content_widget)
    layout.setSpacing(16)
    layout.setContentsMargins(20, 16, 20, 16)
    
    # 1. Batch upload section 
    upload_group = QGroupBox("📁 Batch Image Upload")
    upload_group.setStyleSheet(get_groupbox_style())
    upload_layout = QVBoxLayout(upload_group)
    upload_layout.setSpacing(12)
    upload_layout.setContentsMargins(16, 20, 16, 16)
    
    parent.upload_folder_btn = QPushButton("📁 Upload Image Folder")
    parent.upload_folder_btn.setObjectName("uploadFolderBtn")
    parent.upload_folder_btn.clicked.connect(parent.segmentation_manager.on_upload_folder)
    parent.upload_folder_btn.setStyleSheet(get_button_style("primary", full_width=True))
    upload_layout.addWidget(parent.upload_folder_btn)
    
    parent.folder_info_label = QLabel("No folder selected")
    parent.folder_info_label.setWordWrap(True)
    parent.folder_info_label.setStyleSheet("""
        QLabel {
            font-size: 12px;
            color: #64748b;
            padding: 10px;
            background-color: #f8fafc;
            border: 1px dashed #cbd5e1;
            border-radius: 6px;
        }
    """)
    upload_layout.addWidget(parent.folder_info_label)
    layout.addWidget(upload_group)
    
    # 2. 批量处理提示输入模块
    prompt_group = QGroupBox("⌨️ Batch Single Prompt")
    prompt_group.setStyleSheet(get_groupbox_style())
    prompt_layout = QVBoxLayout(prompt_group)
    prompt_layout.setSpacing(12)
    prompt_layout.setContentsMargins(16, 20, 16, 16)
    
    preset_layout = QHBoxLayout()
    preset_layout.setSpacing(8)
    presets = ["🥯 Stomata", "🧩 Pavement", "🕳️ Aperture"]
    preset_to_text = {
        "🥯 Stomata": "stoma",
        "🧩 Pavement": "pavement-cell",
        "🕳️ Aperture": "area"
    }
    for preset in presets:
        btn = QPushButton(preset)
        btn.clicked.connect(
            lambda checked, p=preset: parent.batch_text_input.setText(preset_to_text.get(p, ""))
        )
        btn.setStyleSheet(get_button_style("outline", small=True))
        preset_layout.addWidget(btn)
    prompt_layout.addLayout(preset_layout)
    
    parent.batch_text_input = QLineEdit()
    parent.batch_text_input.setPlaceholderText('Enter prompt for batch processing...')
    parent.batch_text_input.setStyleSheet(get_input_style())
    prompt_layout.addWidget(parent.batch_text_input)
    layout.addWidget(prompt_group)
    
    # 3. Single Prompt Processing
    process_group = QGroupBox("⚙️ Single Prompt Processing")
    process_group.setStyleSheet(get_groupbox_style())
    process_layout = QVBoxLayout(process_group)
    process_layout.setSpacing(12)
    process_layout.setContentsMargins(16, 20, 16, 16)
    
    parent.batch_segment_btn = QPushButton("🚀 Process All (Single)")
    parent.batch_segment_btn.setObjectName("batchSegmentBtn")
    parent.batch_segment_btn.clicked.connect(parent.segmentation_manager.on_batch_segment)
    parent.batch_segment_btn.setEnabled(False)
    parent.batch_segment_btn.setStyleSheet(get_button_style("action", full_width=True))
    process_layout.addWidget(parent.batch_segment_btn)
    
    parent.batch_progress_label = QLabel("Progress: 0/0 images")
    parent.batch_progress_label.setAlignment(Qt.AlignCenter)
    parent.batch_progress_label.setStyleSheet("font-size: 12px; color: #64748b; margin-top: 4px;")
    process_layout.addWidget(parent.batch_progress_label)
    layout.addWidget(process_group)

    # 4. Multi-prompt batch processing
    multi_batch_group = QGroupBox("🔬 Multi-Prompt Batch")
    multi_batch_group.setStyleSheet(get_groupbox_style())
    multi_batch_layout = QVBoxLayout(multi_batch_group)
    multi_batch_layout.setSpacing(12)
    multi_batch_layout.setContentsMargins(16, 20, 16, 16)
    
    parent.batch_multi_prompt_btn = QPushButton("🚀 Analyze All (Multi)")
    parent.batch_multi_prompt_btn.setObjectName("batchMultiPromptBtn")
    parent.batch_multi_prompt_btn.clicked.connect(parent.segmentation_manager.on_batch_multi_prompt_segmentation)
    parent.batch_multi_prompt_btn.setEnabled(False)
    parent.batch_multi_prompt_btn.setStyleSheet(get_button_style("special", full_width=True))
    multi_batch_layout.addWidget(parent.batch_multi_prompt_btn)
    
    batch_result_label = QLabel("👁️ View Batch Results:")
    batch_result_label.setStyleSheet("font-size: 13px; font-weight: 600; color: #475569; margin-top: 4px;")
    multi_batch_layout.addWidget(batch_result_label)

    batch_result_layout = QHBoxLayout()
    batch_result_layout.setSpacing(8)
    
    parent.batch_show_stomata_btn = QPushButton("🥯 Stomata")
    parent.batch_show_stomata_btn.clicked.connect(parent.segmentation_manager.display_stomata_results)
    parent.batch_show_stomata_btn.setEnabled(False) 
    parent.batch_show_stomata_btn.setStyleSheet(get_button_style("info", small=True))
    batch_result_layout.addWidget(parent.batch_show_stomata_btn)
    
    parent.batch_show_pavement_btn = QPushButton("🧩 Pavement")
    parent.batch_show_pavement_btn.clicked.connect(parent.segmentation_manager.display_pavement_cell_results)
    parent.batch_show_pavement_btn.setEnabled(False)
    parent.batch_show_pavement_btn.setStyleSheet(get_button_style("success", small=True))
    batch_result_layout.addWidget(parent.batch_show_pavement_btn)
    
    parent.batch_show_aperture_btn = QPushButton("🕳️ Aperture")
    parent.batch_show_aperture_btn.clicked.connect(parent.segmentation_manager.display_aperture_results)
    parent.batch_show_aperture_btn.setEnabled(False)
    parent.batch_show_aperture_btn.setStyleSheet(get_button_style("secondary", small=True))
    batch_result_layout.addWidget(parent.batch_show_aperture_btn)
    
    multi_batch_layout.addLayout(batch_result_layout)
    
    parent.multi_batch_progress_label = QLabel("Progress: 0/0 images")
    parent.multi_batch_progress_label.setAlignment(Qt.AlignCenter)
    parent.multi_batch_progress_label.setStyleSheet("font-size: 12px; color: #64748b; margin-top: 4px;")
    multi_batch_layout.addWidget(parent.multi_batch_progress_label)
    
    layout.addWidget(multi_batch_group)
    
    # 5. Export batch results 
    export_group = QGroupBox("💾 Export Batch Results")
    export_group.setStyleSheet(get_groupbox_style())
    export_layout = QVBoxLayout(export_group)
    export_layout.setSpacing(12)
    export_layout.setContentsMargins(16, 20, 16, 16)
    
    parent.export_batch_comprehensive_btn = QPushButton("💾 Export Data")
    parent.export_batch_comprehensive_btn.setObjectName("exportBatchComprehensiveBtn")
    parent.export_batch_comprehensive_btn.clicked.connect(parent.segmentation_manager.on_export_batch_comprehensive_data)
    parent.export_batch_comprehensive_btn.setEnabled(False)
    parent.export_batch_comprehensive_btn.setStyleSheet(get_button_style("warning", full_width=True))
    export_layout.addWidget(parent.export_batch_comprehensive_btn)
    layout.addWidget(export_group)

    # 6. Actions 
    action_group = QGroupBox("🛠️ Actions")
    action_group.setStyleSheet(get_groupbox_style())
    action_layout = QVBoxLayout(action_group)
    action_layout.setSpacing(12)
    action_layout.setContentsMargins(16, 20, 16, 16)
    
    action_btn_layout = QHBoxLayout()
    action_btn_layout.setSpacing(10)
    
    def batch_reset():
        parent.segmentation_manager.on_clear_prompts()
        parent.batch_text_input.clear()

    parent.batch_reset_btn = QPushButton("♻️ Reset")
    parent.batch_reset_btn.clicked.connect(batch_reset)
    parent.batch_reset_btn.setStyleSheet(get_button_style("secondary"))
    action_btn_layout.addWidget(parent.batch_reset_btn)
    
    parent.batch_clear_all_btn = QPushButton("🗑️ Clear All")
    parent.batch_clear_all_btn.clicked.connect(parent.segmentation_manager.on_clear_all)
    parent.batch_clear_all_btn.setStyleSheet(get_button_style("danger"))
    action_btn_layout.addWidget(parent.batch_clear_all_btn)
    
    action_layout.addLayout(action_btn_layout)
    layout.addWidget(action_group)
    
    layout.addStretch()
    content_widget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
    tab_layout.addWidget(content_widget)
    
    return tab_widget

def create_large_fov_tab(parent):
    """大视场标签页"""
    tab_widget = QWidget()
    tab_layout = QVBoxLayout(tab_widget)
    tab_layout.setSpacing(0)
    tab_layout.setContentsMargins(0, 0, 0, 0)
    
    content_widget = QWidget()
    layout = QVBoxLayout(content_widget)
    layout.setSpacing(16)
    layout.setContentsMargins(20, 16, 20, 16)

    # === Image Upload 模块 ===
    upload_group = QGroupBox("📤 Image Upload")
    upload_group.setStyleSheet(get_groupbox_style())
    upload_layout = QVBoxLayout(upload_group)
    upload_layout.setSpacing(12)
    upload_layout.setContentsMargins(16, 20, 16, 16)
    
    parent.fov_upload_btn = QPushButton("📤 Upload High-Res Image")
    parent.fov_upload_btn.clicked.connect(parent.segmentation_manager.on_upload_image)
    parent.fov_upload_btn.setStyleSheet(get_button_style("primary", full_width=True))
    upload_layout.addWidget(parent.fov_upload_btn)
    
    layout.addWidget(upload_group)

    # 1. Tile configuration
    tile_group = QGroupBox("⚙️ Tile Configuration")
    tile_group.setStyleSheet(get_groupbox_style())
    tile_layout = QVBoxLayout(tile_group)
    tile_layout.setSpacing(12)
    tile_layout.setContentsMargins(16, 20, 16, 16)
    
    # Tile size - 修改为每个参数独占一列，防止遮挡
    config_grid = QHBoxLayout()
    config_grid.setSpacing(16)
    
    # Left Column: Tile Width/Height
    left_col = QVBoxLayout()
    left_col.setSpacing(10)
    
    # Width
    width_box = QWidget()
    width_layout = QVBoxLayout(width_box)
    width_layout.setContentsMargins(0,0,0,0)
    width_layout.setSpacing(4)
    tile_width_label = QLabel("Tile Width:")
    tile_width_label.setStyleSheet("font-weight: 600; color: #475569; font-size: 12px;")
    width_layout.addWidget(tile_width_label)
    parent.tile_width_spinbox = QSpinBox()
    parent.tile_width_spinbox.setRange(256, 4096)
    parent.tile_width_spinbox.setValue(512)
    parent.tile_width_spinbox.setSingleStep(128)
    parent.tile_width_spinbox.setStyleSheet(get_spinbox_style())
    width_layout.addWidget(parent.tile_width_spinbox)
    left_col.addWidget(width_box)

    # Height
    height_box = QWidget()
    height_layout = QVBoxLayout(height_box)
    height_layout.setContentsMargins(0,0,0,0)
    height_layout.setSpacing(4)
    tile_height_label = QLabel("Tile Height:")
    tile_height_label.setStyleSheet("font-weight: 600; color: #475569; font-size: 12px;")
    height_layout.addWidget(tile_height_label)
    parent.tile_height_spinbox = QSpinBox()
    parent.tile_height_spinbox.setRange(256, 4096)
    parent.tile_height_spinbox.setValue(512)
    parent.tile_height_spinbox.setSingleStep(128)
    parent.tile_height_spinbox.setStyleSheet(get_spinbox_style())
    height_layout.addWidget(parent.tile_height_spinbox)
    left_col.addWidget(height_box)
    
    config_grid.addLayout(left_col)

    # Right Column: Overlaps
    right_col = QVBoxLayout()
    right_col.setSpacing(10)

    # Overlap X
    ov_x_box = QWidget()
    ov_x_layout = QVBoxLayout(ov_x_box)
    ov_x_layout.setContentsMargins(0,0,0,0)
    ov_x_layout.setSpacing(4)
    overlap_x_label = QLabel("Overlap X (%):")
    overlap_x_label.setStyleSheet("font-weight: 600; color: #475569; font-size: 12px;")
    ov_x_layout.addWidget(overlap_x_label)
    parent.overlap_x_spinbox = QSpinBox()
    parent.overlap_x_spinbox.setRange(0, 50)
    parent.overlap_x_spinbox.setValue(20)
    parent.overlap_x_spinbox.setSuffix("%")
    parent.overlap_x_spinbox.setStyleSheet(get_spinbox_style())
    ov_x_layout.addWidget(parent.overlap_x_spinbox)
    right_col.addWidget(ov_x_box)

    # Overlap Y
    ov_y_box = QWidget()
    ov_y_layout = QVBoxLayout(ov_y_box)
    ov_y_layout.setContentsMargins(0,0,0,0)
    ov_y_layout.setSpacing(4)
    overlap_y_label = QLabel("Overlap Y (%):")
    overlap_y_label.setStyleSheet("font-weight: 600; color: #475569; font-size: 12px;")
    ov_y_layout.addWidget(overlap_y_label)
    parent.overlap_y_spinbox = QSpinBox()
    parent.overlap_y_spinbox.setRange(0, 50)
    parent.overlap_y_spinbox.setValue(20)
    parent.overlap_y_spinbox.setSuffix("%")
    parent.overlap_y_spinbox.setStyleSheet(get_spinbox_style())
    ov_y_layout.addWidget(parent.overlap_y_spinbox)
    right_col.addWidget(ov_y_box)

    config_grid.addLayout(right_col)
    tile_layout.addLayout(config_grid)
    
    # Preview buttons
    preview_layout = QHBoxLayout()
    preview_layout.setSpacing(10)
    parent.preview_tile_btn = QPushButton("🔍 Preview")
    parent.preview_tile_btn.clicked.connect(parent.fov_manager.preview_tiles)
    parent.preview_tile_btn.setStyleSheet(get_button_style("secondary"))
    preview_layout.addWidget(parent.preview_tile_btn)
    
    parent.clear_preview_btn = QPushButton("🗑️ Clear")
    parent.clear_preview_btn.clicked.connect(parent.fov_manager.clear_tile_preview)
    parent.clear_preview_btn.setStyleSheet(get_button_style("danger"))
    preview_layout.addWidget(parent.clear_preview_btn)
    tile_layout.addLayout(preview_layout)

    # Tile Navigation
    nav_layout = QHBoxLayout()
    nav_layout.setSpacing(10)
    
    parent.prev_tile_btn = QPushButton("◀ Prev")
    parent.prev_tile_btn.setObjectName("prevTileBtn")
    if hasattr(parent.fov_manager, 'navigate_tile'):
        parent.prev_tile_btn.clicked.connect(lambda: parent.fov_manager.navigate_tile(-1))
    parent.prev_tile_btn.setEnabled(False)
    parent.prev_tile_btn.setStyleSheet(get_button_style("secondary"))
    nav_layout.addWidget(parent.prev_tile_btn)

    parent.tile_nav_label = QLabel("Tile: 0/0")
    parent.tile_nav_label.setAlignment(Qt.AlignCenter)
    parent.tile_nav_label.setStyleSheet("font-weight: 600; color: #475569; font-size: 13px; min-width: 80px;")
    nav_layout.addWidget(parent.tile_nav_label)

    parent.next_tile_btn = QPushButton("Next ▶")
    parent.next_tile_btn.setObjectName("nextTileBtn")
    if hasattr(parent.fov_manager, 'navigate_tile'):
        parent.next_tile_btn.clicked.connect(lambda: parent.fov_manager.navigate_tile(1))
    parent.next_tile_btn.setEnabled(False)
    parent.next_tile_btn.setStyleSheet(get_button_style("secondary"))
    nav_layout.addWidget(parent.next_tile_btn)

    tile_layout.addLayout(nav_layout)
    layout.addWidget(tile_group)
    
    # 2. FOV Processing Prompt
    fov_prompt_group = QGroupBox("💬 FOV Prompt")
    fov_prompt_group.setStyleSheet(get_groupbox_style())
    fov_prompt_layout = QVBoxLayout(fov_prompt_group)
    fov_prompt_layout.setSpacing(12)
    fov_prompt_layout.setContentsMargins(16, 20, 16, 16)
    
    # Presets
    fov_preset_layout = QHBoxLayout()
    fov_preset_layout.setSpacing(8)
    fov_presets = ["🥯 Stomata", "🧩 Pavement", "🕳️ Aperture"]
    fov_preset_to_text = {
        "🥯 Stomata": "stoma",
        "🧩 Pavement": "pavement-cell",
        "🕳️ Aperture": "area"
    }
    for preset in fov_presets:
        btn = QPushButton(preset)
        btn.clicked.connect(
            lambda checked, p=preset: parent.fov_text_input.setText(fov_preset_to_text.get(p, ""))
        )
        btn.setStyleSheet(get_button_style("outline", small=True))
        fov_preset_layout.addWidget(btn)
    fov_prompt_layout.addLayout(fov_preset_layout)
    
    # Text input
    fov_text_input_layout = QHBoxLayout()
    fov_text_input_layout.setSpacing(10)
    parent.fov_text_input = QLineEdit()
    parent.fov_text_input.setPlaceholderText('Enter prompt for FOV processing...')
    parent.fov_text_input.setStyleSheet(get_input_style())
    fov_text_input_layout.addWidget(parent.fov_text_input)
    
    parent.save_fov_prompt_btn = QPushButton("💾 Save")
    parent.save_fov_prompt_btn.clicked.connect(
        lambda: parent.fov_manager.save_fov_prompt(parent.fov_text_input.text())
    )
    parent.save_fov_prompt_btn.setStyleSheet(get_button_style("secondary"))
    fov_text_input_layout.addWidget(parent.save_fov_prompt_btn)
    fov_prompt_layout.addLayout(fov_text_input_layout)
    
    parent.current_fov_prompt_label = QLabel("Current prompt: None")
    parent.current_fov_prompt_label.setStyleSheet("font-size: 12px; color: #64748b; font-style: italic;")
    fov_prompt_layout.addWidget(parent.current_fov_prompt_label)
    layout.addWidget(fov_prompt_group)
    
    # 3. Process tiles
    process_group = QGroupBox("🔄 Process Tiles")
    process_group.setStyleSheet(get_groupbox_style())
    process_layout = QVBoxLayout(process_group)
    process_layout.setSpacing(12)
    process_layout.setContentsMargins(16, 20, 16, 16)
    
    parent.process_tiles_btn = QPushButton("🚀 Process All Tiles")
    parent.process_tiles_btn.clicked.connect(parent.fov_manager.process_all_tiles)
    parent.process_tiles_btn.setStyleSheet(get_button_style("action", full_width=True))
    process_layout.addWidget(parent.process_tiles_btn)
    
    parent.tile_progress_label = QLabel("Progress: 0/0 tiles")
    parent.tile_progress_label.setAlignment(Qt.AlignCenter)
    parent.tile_progress_label.setStyleSheet("font-size: 12px; color: #64748b; margin-top: 4px;")
    process_layout.addWidget(parent.tile_progress_label)
    layout.addWidget(process_group)
    
    # 4. Merge settings
    merge_group = QGroupBox("🧩 Merge Settings")
    merge_group.setStyleSheet(get_groupbox_style())
    merge_layout = QVBoxLayout(merge_group)
    merge_layout.setSpacing(12)
    merge_layout.setContentsMargins(16, 20, 16, 16)
    
    overlap_thresh_layout = QHBoxLayout()
    overlap_thresh_layout.setSpacing(10)
    region_threshold_label = QLabel("Overlap Threshold:")
    region_threshold_label.setStyleSheet("font-weight: 600; color: #475569; font-size: 13px;")
    overlap_thresh_layout.addWidget(region_threshold_label)
    parent.region_threshold_slider = QSlider(Qt.Horizontal)
    parent.region_threshold_slider.setRange(10, 90)
    parent.region_threshold_slider.setValue(50)
    parent.region_threshold_slider.setStyleSheet(get_slider_style("#059669"))
    overlap_thresh_layout.addWidget(parent.region_threshold_slider)
    parent.region_threshold_label = QLabel("50%")
    parent.region_threshold_label.setStyleSheet("font-weight: 700; color: #059669; font-size: 13px; min-width: 40px;")
    overlap_thresh_layout.addWidget(parent.region_threshold_label)
    merge_layout.addLayout(overlap_thresh_layout)
    
    distance_thresh_layout = QHBoxLayout()
    distance_thresh_layout.setSpacing(10)
    distance_label = QLabel("Distance Threshold:")
    distance_label.setStyleSheet("font-weight: 600; color: #475569; font-size: 13px;")
    distance_thresh_layout.addWidget(distance_label)
    parent.distance_threshold_slider = QSlider(Qt.Horizontal)
    parent.distance_threshold_slider.setRange(5, 50)
    parent.distance_threshold_slider.setValue(15)
    parent.distance_threshold_slider.setStyleSheet(get_slider_style("#4f46e5"))
    distance_thresh_layout.addWidget(parent.distance_threshold_slider)
    parent.distance_threshold_label = QLabel("15 px")
    parent.distance_threshold_label.setStyleSheet("font-weight: 700; color: #4f46e5; font-size: 13px; min-width: 40px;")
    distance_thresh_layout.addWidget(parent.distance_threshold_label)
    merge_layout.addLayout(distance_thresh_layout)
    
    parent.merge_results_btn = QPushButton("✨ Merge All Results")
    parent.merge_results_btn.clicked.connect(parent.fov_manager.merge_tile_results_with_edge_healing)
    parent.merge_results_btn.setEnabled(False)
    parent.merge_results_btn.setStyleSheet(get_button_style("success", full_width=True))
    merge_layout.addWidget(parent.merge_results_btn)
    layout.addWidget(merge_group)
    
    # 5. FOV Multi-prompt processing
    fov_multi_group = QGroupBox("🎯 FOV Multi-Analysis")
    fov_multi_group.setStyleSheet(get_groupbox_style())
    fov_multi_layout = QVBoxLayout(fov_multi_group)
    fov_multi_layout.setSpacing(12)
    fov_multi_layout.setContentsMargins(16, 20, 16, 16)
    
    parent.process_fov_multi_btn = QPushButton("🚀 Process FOV Multi-Prompt")
    parent.process_fov_multi_btn.clicked.connect(parent.segmentation_manager.on_process_fov_multi_prompt)
    parent.process_fov_multi_btn.setEnabled(False)
    parent.process_fov_multi_btn.setStyleSheet(get_button_style("special", full_width=True))
    fov_multi_layout.addWidget(parent.process_fov_multi_btn)
    
    parent.merge_fov_multi_btn = QPushButton("🔗 Merge FOV Multi-Results")
    parent.merge_fov_multi_btn.clicked.connect(parent.segmentation_manager.on_merge_fov_multi_results)
    parent.merge_fov_multi_btn.setEnabled(False)
    parent.merge_fov_multi_btn.setStyleSheet(get_button_style("success", full_width=True))
    fov_multi_layout.addWidget(parent.merge_fov_multi_btn)
    
    fov_result_layout = QHBoxLayout()
    fov_result_layout.setSpacing(8)
    parent.show_fov_stomata_btn = QPushButton("🥯 Stomata")
    parent.show_fov_stomata_btn.clicked.connect(parent.segmentation_manager.display_fov_stomata_results)
    parent.show_fov_stomata_btn.setEnabled(False)
    parent.show_fov_stomata_btn.setStyleSheet(get_button_style("info", small=True))
    fov_result_layout.addWidget(parent.show_fov_stomata_btn)
    
    parent.show_fov_pavement_btn = QPushButton("🧩 Pavement")
    parent.show_fov_pavement_btn.clicked.connect(parent.segmentation_manager.display_fov_pavement_results)
    parent.show_fov_pavement_btn.setEnabled(False)
    parent.show_fov_pavement_btn.setStyleSheet(get_button_style("success", small=True))
    fov_result_layout.addWidget(parent.show_fov_pavement_btn)
    
    parent.show_fov_aperture_btn = QPushButton("🕳️ Aperture")
    parent.show_fov_aperture_btn.clicked.connect(parent.segmentation_manager.display_fov_aperture_results)
    parent.show_fov_aperture_btn.setEnabled(False)
    parent.show_fov_aperture_btn.setStyleSheet(get_button_style("secondary", small=True))
    fov_result_layout.addWidget(parent.show_fov_aperture_btn)
    fov_multi_layout.addLayout(fov_result_layout)
    
    parent.export_fov_comprehensive_btn = QPushButton("📊 Export FOV Data")
    parent.export_fov_comprehensive_btn.clicked.connect(parent.segmentation_manager.on_export_fov_comprehensive_data)
    parent.export_fov_comprehensive_btn.setEnabled(False)
    parent.export_fov_comprehensive_btn.setStyleSheet(get_button_style("warning", full_width=True))
    fov_multi_layout.addWidget(parent.export_fov_comprehensive_btn)
    layout.addWidget(fov_multi_group)
    
    layout.addStretch()
    content_widget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
    tab_layout.addWidget(content_widget)
    
    return tab_widget

def create_view_area(parent):
    """创建底部视图区域"""
    view_widget = QWidget()
    view_widget.setObjectName("viewArea")
    view_layout = QVBoxLayout(view_widget)
    view_layout.setSpacing(12)
    view_layout.setContentsMargins(20, 16, 20, 16)
    
    # Display settings group
    display_group = QGroupBox("👁️ Display Settings")
    display_group.setStyleSheet(get_groupbox_style())
    display_layout = QVBoxLayout(display_group)
    display_layout.setSpacing(14)
    display_layout.setContentsMargins(16, 20, 16, 16)
    
    # Display size control
    size_label = QLabel("📐 Zoom")
    size_label.setStyleSheet("font-weight: 600; color: #475569; font-size: 13px;")
    display_layout.addWidget(size_label)
    
    size_display_layout = QHBoxLayout()
    parent.size_label = QLabel("100%")
    parent.size_label.setStyleSheet("font-weight: 700; color: #4f46e5; font-size: 13px;")
    size_display_layout.addWidget(parent.size_label)
    size_display_layout.addStretch()
    display_layout.addLayout(size_display_layout)
    
    parent.size_slider = QSlider(Qt.Horizontal)
    parent.size_slider.setMinimum(300)
    parent.size_slider.setMaximum(parent.max_display_size)
    parent.size_slider.setValue(960)
    parent.size_slider.valueChanged.connect(parent.on_size_change)
    parent.size_slider.setStyleSheet(get_slider_style("#4f46e5"))
    display_layout.addWidget(parent.size_slider)
    
    # Instance labels
    instance_label = QLabel("🔢 Instance Labels")
    instance_label.setStyleSheet("font-weight: 600; color: #475569; font-size: 13px; margin-top: 4px;")
    display_layout.addWidget(instance_label)
    
    parent.show_labels_combo = QComboBox()
    parent.show_labels_combo.addItems(["Show Index", "Show Index & Area", "Hide Labels"])
    parent.show_labels_combo.currentIndexChanged.connect(parent.update_display)
    parent.show_labels_combo.setStyleSheet(get_combobox_style())
    display_layout.addWidget(parent.show_labels_combo)

    # Font size
    font_label = QLabel("🅰️ Label Font Size")
    font_label.setStyleSheet("font-weight: 600; color: #475569; font-size: 13px; margin-top: 4px;")
    display_layout.addWidget(font_label)
    
    font_display_layout = QHBoxLayout()
    parent.font_size_label = QLabel("10px")
    parent.font_size_label.setStyleSheet("font-weight: 700; color: #059669; font-size: 13px;")
    font_display_layout.addWidget(parent.font_size_label)
    font_display_layout.addStretch()
    display_layout.addLayout(font_display_layout)
    
    parent.font_size_slider = QSlider(Qt.Horizontal)
    parent.font_size_slider.setMinimum(6)
    parent.font_size_slider.setMaximum(20)
    parent.font_size_slider.setValue(10)
    parent.font_size_slider.valueChanged.connect(parent.on_label_size_change)
    parent.font_size_slider.setStyleSheet(get_slider_style("#059669"))
    display_layout.addWidget(parent.font_size_slider)
    
    # Display options
    options_label = QLabel("🎨 Display Options")
    options_label.setStyleSheet("font-weight: 600; color: #475569; font-size: 13px; margin-top: 4px;")
    display_layout.addWidget(options_label)
    
    parent.show_boxes_checkbox = QCheckBox("Show Bounding Boxes")
    parent.show_boxes_checkbox.setChecked(False)
    parent.show_boxes_checkbox.stateChanged.connect(parent.update_display)
    parent.show_boxes_checkbox.setStyleSheet(get_checkbox_style())
    display_layout.addWidget(parent.show_boxes_checkbox)
    
    # Dark mode
    dark_mode_checkbox = QCheckBox("🌙 Dark Mode")
    dark_mode_checkbox.stateChanged.connect(parent.toggle_dark_mode)
    dark_mode_checkbox.setStyleSheet(get_checkbox_style())
    display_layout.addWidget(dark_mode_checkbox)
    
    # Axis display
    axis_label = QLabel("📏 Measurement Axes")
    axis_label.setStyleSheet("font-weight: 600; color: #475569; font-size: 13px; margin-top: 4px;")
    display_layout.addWidget(axis_label)
    
    parent.show_major_axis_checkbox = QCheckBox("🟡 Show Major Axis")
    parent.show_major_axis_checkbox.setChecked(False)
    parent.show_major_axis_checkbox.stateChanged.connect(parent.toggle_major_axis)
    parent.show_major_axis_checkbox.setStyleSheet(get_checkbox_style())
    display_layout.addWidget(parent.show_major_axis_checkbox)
    
    parent.show_minor_axis_checkbox = QCheckBox("🔵 Show Minor Axis")
    parent.show_minor_axis_checkbox.setChecked(False)
    parent.show_minor_axis_checkbox.stateChanged.connect(parent.toggle_minor_axis)
    parent.show_minor_axis_checkbox.setStyleSheet(get_checkbox_style())
    display_layout.addWidget(parent.show_minor_axis_checkbox)
    
    parent.recalculate_axes_btn = QPushButton("🔄 Recalculate Axes")
    parent.recalculate_axes_btn.clicked.connect(parent.recalculate_all_axes)
    parent.recalculate_axes_btn.setStyleSheet(get_button_style("secondary", full_width=True))
    display_layout.addWidget(parent.recalculate_axes_btn)
    
    view_layout.addWidget(display_group)
    
    return view_widget

# ==================== STYLE HELPER FUNCTIONS ====================

def get_groupbox_style():
    """返回统一的GroupBox样式"""
    return """
        QGroupBox {
            font-weight: 700;
            font-size: 14px;
            color: #334155;
            border: 1px solid #cbd5e1;
            border-radius: 8px;
            margin-top: 8px;
            padding-top: 10px;
            background-color: white;
        }
        QGroupBox::title {
            subcontrol-origin: margin;
            left: 10px;
            padding: 0 5px;
            background-color: transparent;
        }
    """

def get_input_style():
    """返回输入框样式"""
    return """
        QLineEdit {
            padding: 8px 10px;
            border: 1px solid #cbd5e1;
            border-radius: 6px;
            font-size: 13px;
            color: #1e293b;
            background-color: #ffffff;
        }
        QLineEdit:focus {
            border: 1px solid #4f46e5;
            outline: none;
        }
    """

def get_spinbox_style():
    """返回SpinBox样式 - 增加最小高度防止遮挡"""
    return """
        QSpinBox {
            padding: 5px 10px;
            min-height: 32px; /* 关键修复：增加最小高度 */
            border: 1px solid #cbd5e1;
            border-radius: 6px;
            font-size: 13px;
            color: #1e293b;
        }
        QSpinBox:hover {
            border-color: #94a3b8;
        }
        QSpinBox:focus {
            border: 1px solid #4f46e5;
        }
    """

def get_combobox_style(bg_color="#ffffff"):
    """返回下拉框样式"""
    return f"""
        QComboBox {{
            padding: 8px 10px;
            border: 1px solid #cbd5e1;
            border-radius: 6px;
            font-size: 13px;
            color: #1e293b;
            background-color: {bg_color};
        }}
        QComboBox:hover {{
            border-color: #94a3b8;
        }}
        QComboBox::drop-down {{
            border: none;
            width: 24px;
        }}
    """

def get_checkbox_style():
    """返回复选框样式"""
    return """
        QCheckBox {
            font-size: 13px;
            color: #475569;
            spacing: 8px;
            padding: 4px 0;
        }
        QCheckBox::indicator {
            width: 18px;
            height: 18px;
            border: 1px solid #cbd5e1;
            border-radius: 4px;
            background: white;
        }
        QCheckBox::indicator:checked {
            background-color: #4f46e5;
            border-color: #4f46e5;
        }
    """

def get_slider_style(color="#4f46e5"):
    """返回滑动条样式"""
    return f"""
        QSlider::groove:horizontal {{
            height: 6px;
            background: #e2e8f0;
            border-radius: 3px;
        }}
        QSlider::sub-page:horizontal {{
            background: {color};
            border-radius: 3px;
        }}
        QSlider::handle:horizontal {{
            background: #ffffff;
            border: 2px solid {color};
            width: 18px;
            height: 18px;
            margin: -6px 0;
            border-radius: 9px;
        }}
        QSlider::handle:horizontal:hover {{
            background: #f8fafc;
        }}
    """

def get_button_style(button_type="primary", full_width=False, small=False):
    """
    Scientific UI Button Palette - Updated with 'browse' style
    """
    base_style = """
        QPushButton {
            border: none;
            border-radius: 6px;
            font-weight: 600;
            font-size: 13px;
            font-family: 'Segoe UI', sans-serif;
    """
    
    if small:
        base_style += "padding: 6px 12px;"
    elif full_width:
        base_style += "padding: 10px; width: 100%;"
    else:
        base_style += "padding: 8px 16px;"
    
    # 配色方案
    if button_type == "primary": # Indigo (Load, Upload)
        base_style += """
            background-color: #4f46e5; 
            color: white;
        }
        QPushButton:hover { background-color: #4338ca; }
        QPushButton:pressed { background-color: #3730a3; }
        """
    elif button_type == "secondary": # Slate (Reset, Clear)
        base_style += """
            background-color: #f1f5f9;
            color: #475569;
            border: 1px solid #cbd5e1;
        }
        QPushButton:hover { background-color: #e2e8f0; border-color: #94a3b8; }
        QPushButton:pressed { background-color: #cbd5e1; }
        """
    elif button_type == "browse": # [新增] Sky Blue (Browse Folder)
        base_style += """
            background-color: #e0f2fe; /* Light Sky Blue */
            color: #0369a1;            /* Dark Sky Blue Text */
            border: 1px solid #bae6fd;
        }
        QPushButton:hover { background-color: #bae6fd; border-color: #7dd3fc; }
        QPushButton:pressed { background-color: #7dd3fc; }
        """
    elif button_type == "success": # Teal/Emerald (Merge)
        base_style += """
            background-color: #059669;
            color: white;
        }
        QPushButton:hover { background-color: #047857; }
        QPushButton:pressed { background-color: #065f46; }
        """
    elif button_type == "danger": # Rose (Delete)
        base_style += """
            background-color: #F08080; 
            color: white;
        }
        QPushButton:hover { background-color: #E57373; } /* Slightly darker for hover */
        QPushButton:pressed { background-color: #EF5350; } /* Even darker for press */
        """
    elif button_type == "warning": # Amber (Export)
        base_style += """
            background-color: #d97706;
            color: white;
        }
        QPushButton:hover { background-color: #b45309; }
        QPushButton:pressed { background-color: #92400e; }
        """
    elif button_type == "info": # Sky (Info)
        base_style += """
            background-color: #0284c7;
            color: white;
        }
        QPushButton:hover { background-color: #0369a1; }
        QPushButton:pressed { background-color: #075985; }
        """
    elif button_type == "action": # Orange (Segment)
        base_style += """
            background-color: #ea580c;
            color: white;
        }
        QPushButton:hover { background-color: #c2410c; }
        QPushButton:pressed { background-color: #9a3412; }
        """
    elif button_type == "special": # Violet (Multi-Prompt)
        base_style += """
            background-color: #7c3aed;
            color: white;
        }
        QPushButton:hover { background-color: #6d28d9; }
        QPushButton:pressed { background-color: #5b21b6; }
        """
    elif button_type == "outline": # Blue Outline (Presets)
        base_style += """
            background-color: #f8fafc;
            color: #4f46e5;
            border: 1px solid #e0e7ff;
            text-align: left;
        }
        QPushButton:hover { background-color: #eef2ff; border-color: #c7d2fe; }
        QPushButton:pressed { background-color: #e0e7ff; }
        """
    
    base_style += """
        QPushButton:disabled {
            background-color: #e2e8f0;
            color: #94a3b8;
            border: none;
        }
    """
    
    return base_style
