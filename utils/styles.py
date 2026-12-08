# utils/styles.py
def get_global_stylesheet(dark_mode=False):
    if dark_mode:
        # 深色模式
        return """
        * {
            font-family: "Segoe UI", "Microsoft YaHei", sans-serif;
            font-size: 13px;
            color: #e2e8f0;
            background-color: #0f172a;
        }

        QMainWindow {
            background-color: #0f172a;
        }

        #leftPanel, #rightPanel {
            background-color: #1e293b;
            border: none;
        }

        .card {
            background-color: #1e293b;
            border: 1px solid #334155;
            border-radius: 8px;
            padding: 8px;
            box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.3);
        }

        QPushButton {
            background-color: #3b82f6;
            color: #ffffff;
            border: none;
            border-radius: 6px;
            padding: 8px 16px;
            font-weight: 600;
        }

        QPushButton:hover {
            background-color: #2563eb;
            box-shadow: 0 4px 8px rgba(0, 0, 0, 0.2);
        }

        QPushButton:pressed {
            background-color: #1d4ed8;
        }

        QPushButton:disabled {
            background-color: #475569;
            color: #94a3b8;
        }

        /* 特定按钮颜色（保持原功能语义） */
        QPushButton#segmentBtn         { background-color: #10b981; }
        QPushButton#segmentBtn:hover   { background-color: #059669; }
        QPushButton#clearBtn           { background-color: #ef4444; }
        QPushButton#clearBtn:hover     { background-color: #dc2626; }
        QPushButton#boxSegmentBtn      { background-color: #f59e0b; }
        QPushButton#boxSegmentBtn:hover{ background-color: #d97706; }
        QPushButton#loadModelBtn       { background-color: #8b5cf6; }
        QPushButton#loadModelBtn:hover { background-color: #7c3aed; }
        QPushButton#uploadBtn          { background-color: #06b6d4; }
        QPushButton#uploadBtn:hover    { background-color: #0891b2; }
        QPushButton#calcPhenotypeBtn   { background-color: #14b8a6; }
        QPushButton#calcPhenotypeBtn:hover { background-color: #0d9488; }
        QPushButton#exportBtn          { background-color: #8b5cf6; }
        QPushButton#exportBtn:hover    { background-color: #7c3aed; }
        QPushButton#loadLLMBtn         { background-color: #ec4899; }
        QPushButton#loadLLMBtn:hover   { background-color: #db2777; }
        QPushButton#unloadLLMBtn       { background-color: #ef4444; }
        QPushButton#unloadLLMBtn:hover { background-color: #dc2626; }

        QLineEdit, QTextEdit, QDoubleSpinBox, QComboBox, QTextBrowser {
            background-color: #334155;
            border: 1px solid #475569;
            border-radius: 6px;
            padding: 8px;
            color: #e2e8f0;
        }

        QLineEdit:focus, QTextEdit:focus, QDoubleSpinBox:focus, QComboBox:focus {
            border: 1px solid #3b82f6;
            box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.3);
        }

        QSlider::groove:horizontal {
            height: 8px;
            background: #475569;
            border-radius: 4px;
        }

        QSlider::handle:horizontal {
            background: #3b82f6;
            width: 18px;
            height: 18px;
            border-radius: 9px;
            margin: -5px 0;
        }

        QSlider::handle:horizontal:hover {
            background: #2563eb;
        }

        QScrollBar:vertical {
            background: #1e293b;
            width: 10px;
            border-radius: 5px;
        }

        QScrollBar::handle:vertical {
            background: #475569;
            border-radius: 5px;
            min-height: 20px;
        }

        QLabel#statusLabel {
            background-color: #334155;
            border-radius: 8px;
            padding: 12px;
            color: #94a3b8;
        }

        #phenotypeDisplay, #chatDisplay {
            background-color: #1e293b;
            border: 1px solid #334155;
            border-radius: 8px;
        }
        """
    else:
        # 浅色模式（默认）
        return """
        * {
            font-family: "Segoe UI", "Microsoft YaHei", sans-serif;
            font-size: 13px;
            color: #1f2937;
            background-color: #f8fafc;
        }

        QMainWindow {
            background-color: #f8fafc;
        }

        #leftPanel, #rightPanel {
            background-color: #ffffff;
            border: none;
        }

        .card {
            background-color: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 8px;
            padding: 8px;
            box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05);
        }

        QPushButton {
            background-color: #3b82f6;
            color: #ffffff;
            border: none;
            border-radius: 6px;
            padding: 8px 16px;
            font-weight: 600;
        }

        QPushButton:hover {
            background-color: #2563eb;
            box-shadow: 0 4px 8px rgba(0, 0, 0, 0.1);
        }

        QPushButton:pressed {
            background-color: #1d4ed8;
        }

        QPushButton:disabled {
            background-color: #e2e8f0;
            color: #94a3b8;
        }

        /* 特定按钮颜色（保持原功能语义） */
        QPushButton#segmentBtn         { background-color: #10b981; }
        QPushButton#segmentBtn:hover   { background-color: #059669; }
        QPushButton#clearBtn           { background-color: #ef4444; }
        QPushButton#clearBtn:hover     { background-color: #dc2626; }
        QPushButton#boxSegmentBtn      { background-color: #f59e0b; }
        QPushButton#boxSegmentBtn:hover{ background-color: #d97706; }
        QPushButton#loadModelBtn       { background-color: #8b5cf6; }
        QPushButton#loadModelBtn:hover { background-color: #7c3aed; }
        QPushButton#uploadBtn          { background-color: #06b6d4; }
        QPushButton#uploadBtn:hover    { background-color: #0891b2; }
        QPushButton#calcPhenotypeBtn   { background-color: #14b8a6; }
        QPushButton#calcPhenotypeBtn:hover { background-color: #0d9488; }
        QPushButton#exportBtn          { background-color: #8b5cf6; }
        QPushButton#exportBtn:hover    { background-color: #7c3aed; }
        QPushButton#loadLLMBtn         { background-color: #ec4899; }
        QPushButton#loadLLMBtn:hover   { background-color: #db2777; }
        QPushButton#unloadLLMBtn       { background-color: #ef4444; }
        QPushButton#unloadLLMBtn:hover { background-color: #dc2626; }

        QLineEdit, QTextEdit, QDoubleSpinBox, QComboBox, QTextBrowser {
            background-color: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 6px;
            padding: 8px;
            color: #1f2937;
        }

        QLineEdit:focus, QTextEdit:focus, QDoubleSpinBox:focus, QComboBox:focus {
            border: 1px solid #3b82f6;
            box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.2);
        }

        QSlider::groove:horizontal {
            height: 8px;
            background: #e2e8f0;
            border-radius: 4px;
        }

        QSlider::handle:horizontal {
            background: #3b82f6;
            width: 18px;
            height: 18px;
            border-radius: 9px;
            margin: -5px 0;
        }

        QSlider::handle:horizontal:hover {
            background: #2563eb;
        }

        QScrollBar:vertical {
            background: #f8fafc;
            width: 10px;
            border-radius: 5px;
        }

        QScrollBar::handle:vertical {
            background: #cbd5e1;
            border-radius: 5px;
            min-height: 20px;
        }

        QLabel#statusLabel {
            background-color: #f1f5f9;
            border-radius: 8px;
            padding: 12px;
            color: #475569;
        }

        #phenotypeDisplay, #chatDisplay {
            background-color: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 8px;
        }
        """