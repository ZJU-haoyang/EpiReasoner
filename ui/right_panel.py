# file: right_panel.py - Harmonized with Left Panel Scientific UI
from PyQt5.QtWidgets import QVBoxLayout, QHBoxLayout, QFrame, QScrollArea, QSizePolicy
from ui.localized_widgets import QWidget, QLabel, QPushButton, QLineEdit, QComboBox, QTextBrowser, QGroupBox
from PyQt5.QtCore import Qt
from ui.controls import NoWheelComboBox as QComboBox

def create_right_panel(parent):
    # 创建一个主容器，允许滚动
    scroll_area = QScrollArea()
    scroll_area.setWidgetResizable(True)
    scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
    scroll_area.setMinimumWidth(380)
    scroll_area.setMaximumWidth(500)
    
    # 样式优化：与 Left Panel 完全一致的极简滚动条和背景
    scroll_area.setStyleSheet("""
        QScrollArea {
            border: none;
            background-color: #f8fafc;
        }
        QScrollBar:vertical {
            border: none;
            background: #f1f5f9;
            width: 8px;
            margin: 0px; 
            border-radius: 4px;
        }
        QScrollBar::handle:vertical {
            background: #cbd5e1;
            min-height: 20px;
            border-radius: 4px;
        }
        QScrollBar::handle:vertical:hover {
            background: #94a3b8;
        }
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
            height: 0px;
        }
    """)

    # 创建主内容部件
    content_widget = QWidget()
    content_widget.setObjectName("rightPanelContent")
    content_widget.setStyleSheet("background-color: #f8fafc;") 
    layout = QVBoxLayout(content_widget)
    # 保持与左侧一致的间距
    layout.setSpacing(16) 
    layout.setContentsMargins(20, 16, 20, 16) 

    # ==================== TITLE SECTION ====================
    title_section = QWidget()
    title_layout = QVBoxLayout(title_section)
    title_layout.setContentsMargins(0, 0, 0, 0)
    title_layout.setSpacing(12)

    # 主标题 - 与左侧 "EpiVision Console" 风格一致
    title_label = QLabel("🧠 EpiBrain Assistant")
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
    title_layout.addWidget(title_label)

    # Workflow Status Card - 模仿左侧 "Status Card" 样式
    workflow_card = QWidget()
    workflow_card.setStyleSheet("""
        QWidget {
            background-color: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 10px;
        }
    """)
    workflow_layout = QVBoxLayout(workflow_card)
    workflow_layout.setContentsMargins(16, 12, 16, 12)
    
    workflow_header = QLabel("📋 Workflow Guide")
    workflow_header.setStyleSheet("font-weight: 700; color: #475569; font-size: 13px; border: none;")
    workflow_layout.addWidget(workflow_header)

    status_note = QLabel("1. Load EpiBrain ➔ 2. Chat / Analyze ➔ 3. Export")
    status_note.setAlignment(Qt.AlignCenter)
    status_note.setStyleSheet("""
        QLabel {
            font-size: 13px;
            color: #334155;
            padding: 8px;
            background-color: #f1f5f9;
            border-radius: 6px;
            font-weight: 600;
            border: none;
        }
    """)
    workflow_layout.addWidget(status_note)
    title_layout.addWidget(workflow_card)

    layout.addWidget(title_section)

    # Separator
    separator1 = QFrame()
    separator1.setFrameShape(QFrame.HLine)
    separator1.setStyleSheet("background-color: #e2e8f0; margin: 4px 0;")
    separator1.setFixedHeight(1)
    layout.addWidget(separator1)

    # ==================== 1. LLM MODEL SETUP ====================
    llm_group = QGroupBox("1. 🤖 EpiBrain Model Setup")
    llm_group.setStyleSheet(get_groupbox_style())
    llm_layout = QVBoxLayout(llm_group)
    llm_layout.setSpacing(12)
    llm_layout.setContentsMargins(16, 20, 16, 16)

    # Model Selection Row
    model_sel_layout = QHBoxLayout()
    model_sel_layout.setSpacing(10)
    
    parent.model_selector = QComboBox()
    parent.model_selector.addItems(["EpiBrain", "Custom Model"])
    parent.model_selector.setMinimumWidth(130)
    if hasattr(parent.llm_manager, 'on_model_selected'):
        parent.model_selector.currentIndexChanged.connect(parent.llm_manager.on_model_selected)
    parent.model_selector.setStyleSheet(get_combobox_style())
    model_sel_layout.addWidget(parent.model_selector)
    
    parent.browse_llm_btn = QPushButton("📂 Browse Path")
    parent.browse_llm_btn.setToolTip("Browse for custom model directory")
    if hasattr(parent.llm_manager, 'on_browse_llm'):
        parent.browse_llm_btn.clicked.connect(parent.llm_manager.on_browse_llm)
    parent.browse_llm_btn.setStyleSheet(get_button_style("browse", small=True))
    model_sel_layout.addWidget(parent.browse_llm_btn)
    
    llm_layout.addLayout(model_sel_layout)

    # Path Input
    parent.llm_path_input = QLineEdit()
    parent.llm_path_input.setPlaceholderText("Model directory path...")
    parent.llm_path_input.setText(parent.llm_manager.default_model_path)
    parent.llm_path_input.setStyleSheet(get_input_style())
    llm_layout.addWidget(parent.llm_path_input)

    # Action Buttons
    action_layout = QHBoxLayout()
    action_layout.setSpacing(10)
    
    parent.load_llm_btn = QPushButton("🔌 Load Model")
    parent.load_llm_btn.setObjectName("loadLLMBtn")
    if hasattr(parent.llm_manager, 'load_llm'):
        parent.load_llm_btn.clicked.connect(parent.llm_manager.load_llm)
    parent.load_llm_btn.setStyleSheet(get_button_style("primary"))
    action_layout.addWidget(parent.load_llm_btn)
    
    parent.unload_llm_btn = QPushButton("💤 Unload")
    parent.unload_llm_btn.setObjectName("unloadLLMBtn")
    if hasattr(parent.llm_manager, 'on_unload_llm'):
        parent.unload_llm_btn.clicked.connect(parent.llm_manager.on_unload_llm)
    parent.unload_llm_btn.setEnabled(False)
    parent.unload_llm_btn.setStyleSheet(get_button_style("danger_light"))
    action_layout.addWidget(parent.unload_llm_btn)
    
    llm_layout.addLayout(action_layout)

    # Status Indicator (Styled like Left Panel Status Label)
    parent.llm_status_label = QLabel("🟡 Status: Model Not Loaded")
    parent.llm_status_label.setStyleSheet("""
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
    llm_layout.addWidget(parent.llm_status_label)

    layout.addWidget(llm_group)

    # ==================== 2. CHAT INTERFACE ====================
    chat_group = QGroupBox("2. 💭 Chat Interface")
    chat_group.setStyleSheet(get_groupbox_style())
    chat_layout = QVBoxLayout(chat_group)
    chat_layout.setSpacing(12)
    chat_layout.setContentsMargins(16, 20, 16, 16)

    # Chat Tools Header
    tools_layout = QHBoxLayout()
    
    parent.clear_chat_btn = QPushButton("🧹 Clear History")
    parent.clear_chat_btn.setObjectName("clearChatBtn")
    if hasattr(parent.llm_manager, 'on_clear_chat'):
        parent.clear_chat_btn.clicked.connect(parent.llm_manager.on_clear_chat)
    parent.clear_chat_btn.setEnabled(False)
    parent.clear_chat_btn.setStyleSheet(get_button_style("secondary", small=True))
    
    tools_layout.addWidget(parent.clear_chat_btn)
    tools_layout.addStretch()

    parent.llm_resource_label = QLabel("💾 GPU: -")
    parent.llm_resource_label.setStyleSheet("font-size: 12px; color: #64748b; font-weight: 600; margin-right: 10px;")
    tools_layout.addWidget(parent.llm_resource_label)
    
    # Resource Stats (Mini labels)
    parent.token_counter = QLabel("Tokens: 0")
    parent.token_counter.setStyleSheet("font-size: 12px; color: #64748b; font-weight: 600;")
    tools_layout.addWidget(parent.token_counter)
    
    chat_layout.addLayout(tools_layout)

    # Chat Display
    parent.chat_display = QTextBrowser()
    parent.chat_display.setProperty('i18n_skip_content',True)
    parent.chat_display.setObjectName("chatDisplay")
    parent.chat_display.setOpenExternalLinks(True)
    parent.chat_display.setMinimumHeight(300)
    parent.chat_display.setMaximumHeight(450)
    parent.chat_display.setPlaceholderText("💡 System Ready.\n\nAsk about:\n• Image segmentation results\n• Biological interpretation\n• Statistical outliers")
    parent.chat_display.setStyleSheet("""
        QTextBrowser {
            background-color: #ffffff;
            border: 1px solid #cbd5e1;
            border-radius: 6px;
            font-family: 'Segoe UI', sans-serif;
            font-size: 13px;
            line-height: 1.5;
            color: #1e293b;
            padding: 12px;
        }
        QTextBrowser:focus {
            border: 1px solid #4f46e5;
        }
    """)
    chat_layout.addWidget(parent.chat_display)

    # Input Area
    input_layout = QHBoxLayout()
    input_layout.setSpacing(8)
    
    parent.chat_input = QLineEdit()
    parent.chat_input.setPlaceholderText("Type a message to the AI...")
    if hasattr(parent.llm_manager, 'on_send_chat'):
        parent.chat_input.returnPressed.connect(parent.llm_manager.on_send_chat)
    parent.chat_input.setEnabled(False)
    parent.chat_input.setStyleSheet(get_input_style())
    input_layout.addWidget(parent.chat_input, 1)
    
    parent.send_chat_btn = QPushButton("📨 Send")
    parent.send_chat_btn.setObjectName("sendChatBtn")
    if hasattr(parent.llm_manager, 'on_send_chat'):
        parent.send_chat_btn.clicked.connect(parent.llm_manager.on_send_chat)
    parent.send_chat_btn.setEnabled(False)
    parent.send_chat_btn.setFixedWidth(80)
    parent.send_chat_btn.setStyleSheet(get_button_style("primary"))
    input_layout.addWidget(parent.send_chat_btn)
    
    chat_layout.addLayout(input_layout)
    layout.addWidget(chat_group)

    layout.addStretch()
    scroll_area.setWidget(content_widget)

    return scroll_area

# ==================== STYLE HELPER FUNCTIONS (Identical to Left Panel) ====================

def get_groupbox_style():
    """返回统一的GroupBox样式 - Scientific UI"""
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
    """返回输入框样式 - Clean White"""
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
        QDoubleSpinBox {
            padding: 5px 10px;
            min-height: 32px;
            border: 1px solid #cbd5e1;
            border-radius: 6px;
            font-size: 13px;
            color: #1e293b;
        }
        QDoubleSpinBox:hover {
            border-color: #94a3b8;
        }
        QDoubleSpinBox:focus {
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

def get_button_style(button_type="primary", full_width=False, small=False):
    """
    Scientific UI Button Palette - Updated with 'danger_light' style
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
    
    # --- 配色方案更新 ---
    if button_type == "primary": # Indigo
        base_style += """
            background-color: #4f46e5; 
            color: white;
        }
        QPushButton:hover { background-color: #4338ca; }
        QPushButton:pressed { background-color: #3730a3; }
        """
    elif button_type == "danger": # Rose (Standard Dark Red)
        base_style += """
            background-color: #be123c; 
            color: white;
        }
        QPushButton:hover { background-color: #9f1239; }
        QPushButton:pressed { background-color: #881337; }
        """
    elif button_type == "danger_light": # [新增] Light Coral (#F08080)
        base_style += """
            background-color: #F08080; 
            color: white;
        }
        QPushButton:hover { background-color: #E57373; } /* Slightly darker for hover */
        QPushButton:pressed { background-color: #EF5350; } /* Even darker for press */
        """
    elif button_type == "secondary": # Slate
        base_style += """
            background-color: #f1f5f9;
            color: #475569;
            border: 1px solid #cbd5e1;
        }
        QPushButton:hover { background-color: #e2e8f0; border-color: #94a3b8; }
        QPushButton:pressed { background-color: #cbd5e1; }
        """
    elif button_type == "browse": # Sky Blue
        base_style += """
            background-color: #e0f2fe;
            color: #0369a1;
            border: 1px solid #bae6fd;
        }
        QPushButton:hover { background-color: #bae6fd; border-color: #7dd3fc; }
        QPushButton:pressed { background-color: #7dd3fc; }
        """
    # ... (其他 success, warning, info, action 等保持不变) ...
    elif button_type == "success": 
        base_style += """
            background-color: #059669; 
            color: white; 
        }
        QPushButton:hover { background-color: #047857; }
        QPushButton:pressed { background-color: #065f46; }
        """
    elif button_type == "warning": 
        base_style += """
            background-color: #d97706; 
            color: white; 
        }
        QPushButton:hover { background-color: #b45309; }
        QPushButton:pressed { background-color: #92400e; }
        """
    elif button_type == "info": 
        base_style += """
            background-color: #0284c7; 
            color: white; 
        }
        QPushButton:hover { background-color: #0369a1; }
        QPushButton:pressed { background-color: #075985; }
        """
    elif button_type == "action": 
        base_style += """
            background-color: #ea580c; 
            color: white; 
        }
        QPushButton:hover { background-color: #c2410c; }
        QPushButton:pressed { background-color: #9a3412; }
        """
    
    base_style += """
        QPushButton:disabled {
            background-color: #e2e8f0;
            color: #94a3b8;
            border: none;
        }
    """
    
    return base_style
