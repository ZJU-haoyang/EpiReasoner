"""Existing calibration and measurements embedded in the left workspace."""
from PyQt5.QtWidgets import QVBoxLayout, QHBoxLayout, QFrame, QDoubleSpinBox
from ui.localized_widgets import QGroupBox, QPushButton, QLabel, QTextEdit
from ui.phenotype_styles import card, text_label
from ui.right_panel import get_groupbox_style, get_button_style, get_spinbox_style


def create_scale_configuration(parent):
    # The shared spatial calibration applies to all analysis modes.
    scale_group = QGroupBox("Scale Calibration")
    scale_group.setStyleSheet(get_groupbox_style())
    scale_group.setObjectName("scaleCalibrationPanel")
    scale_layout = QVBoxLayout(scale_group)
    scale_layout.setSpacing(12)
    scale_layout.setContentsMargins(16, 20, 16, 16)

    # Row 1: Image Controls
    img_row = QHBoxLayout()
    img_row.setSpacing(10)

    parent.load_scale_img_btn = QPushButton("📂 Load Image")
    parent.load_scale_img_btn.setToolTip("Load a micrometer image")
    if hasattr(parent, 'on_load_scale_image'):
        parent.load_scale_img_btn.clicked.connect(parent.on_load_scale_image)
    parent.load_scale_img_btn.setStyleSheet(get_button_style("browse", small=True))
    img_row.addWidget(parent.load_scale_img_btn, 1)

    parent.remove_scale_img_btn = QPushButton("🗑️ Close")
    parent.remove_scale_img_btn.setToolTip("Close scale image view")
    if hasattr(parent, 'on_remove_scale_image'):
        parent.remove_scale_img_btn.clicked.connect(parent.on_remove_scale_image)
    parent.remove_scale_img_btn.setEnabled(False)
    parent.remove_scale_img_btn.setStyleSheet(get_button_style("danger_light", small=True))
    img_row.addWidget(parent.remove_scale_img_btn)

    scale_layout.addLayout(img_row)

    # Row 2: Draw Button
    parent.start_measure_btn = QPushButton("📐 Draw Reference Line")
    parent.start_measure_btn.setToolTip("Click points on image to measure scale bar")
    if hasattr(parent, 'on_calibrate_scale'):
        parent.start_measure_btn.clicked.connect(parent.on_calibrate_scale)
    parent.start_measure_btn.setEnabled(False) 
    parent.start_measure_btn.setStyleSheet(get_button_style("success", full_width=True))
    scale_layout.addWidget(parent.start_measure_btn)

    # Row 3: Resolution Setting (Card Style)
    res_card = QFrame()
    res_card.setStyleSheet("background-color: #f8fafc; border: 1px solid #e2e8f0; border-radius: 6px;")
    res_layout = QVBoxLayout(res_card)
    res_layout.setContentsMargins(12, 12, 12, 12)
    res_layout.setSpacing(6)
    
    res_label = QLabel("Spatial Resolution (px/μm)")
    res_label.setStyleSheet("font-weight: 400; color: #475569; font-size: 12px;")
    res_layout.addWidget(res_label)
    
    input_row = QHBoxLayout()
    input_row.setSpacing(8)
    
    parent.scale_spinbox = QDoubleSpinBox()
    parent.scale_spinbox.setMinimum(0.0001)
    parent.scale_spinbox.setMaximum(10000.0)
    parent.scale_spinbox.setValue(1.0)
    parent.scale_spinbox.setSingleStep(0.1)
    parent.scale_spinbox.setDecimals(4) 
    if hasattr(parent, 'on_scale_factor_changed'):
        parent.scale_spinbox.valueChanged.connect(parent.on_scale_factor_changed)
    parent.scale_spinbox.setStyleSheet(get_spinbox_style())
    input_row.addWidget(parent.scale_spinbox, 1)

    parent.reset_scale_btn = QPushButton("Reset (1.0)")
    parent.reset_scale_btn.setToolTip("Reset to 1.0 px/μm")
    if hasattr(parent, 'unload_scale'):
        parent.reset_scale_btn.clicked.connect(parent.unload_scale)
    else:
        parent.reset_scale_btn.clicked.connect(lambda: parent.scale_spinbox.setValue(1.0))
    parent.reset_scale_btn.setFixedWidth(110)
    parent.reset_scale_btn.setStyleSheet(get_button_style("warning", small=True))
    input_row.addWidget(parent.reset_scale_btn)
    
    res_layout.addLayout(input_row)
    scale_layout.addWidget(res_card)
    return scale_group



def create_measurement_panel(parent):
    # Numeric results use the original segmentation controller.
    phenotype_group = card()
    phenotype_group.setObjectName("basicPhenotypePanel")
    phenotype_layout = QVBoxLayout(phenotype_group)
    phenotype_layout.setSpacing(12)
    phenotype_layout.setContentsMargins(14, 12, 14, 12)
    phenotype_layout.addWidget(text_label("Current image measurements", "heading"))
    phenotype_layout.addWidget(text_label("Calculate measurements for the active segmentation. Export the current results or the completed batch."))

    # Preserve existing calculate/export callbacks.
    btn_row = QHBoxLayout()
    btn_row.setSpacing(10)
    
    parent.calc_phenotype_btn = QPushButton("Calculate")
    parent.calc_phenotype_btn.setObjectName("calcPhenotypeBtn")
    if hasattr(parent.segmentation_manager, 'on_calc_phenotype'):
        parent.calc_phenotype_btn.clicked.connect(parent.segmentation_manager.on_calc_phenotype)
    elif hasattr(parent, 'on_calc_phenotype'):
        parent.calc_phenotype_btn.clicked.connect(parent.on_calc_phenotype)
    parent.calc_phenotype_btn.setProperty("role", "primary")
    btn_row.addWidget(parent.calc_phenotype_btn)
    
    parent.export_btn = QPushButton("Export data")
    parent.export_btn.setObjectName("exportBtn")
    if hasattr(parent.segmentation_manager, 'on_export_data'):
        parent.export_btn.clicked.connect(parent.segmentation_manager.on_export_data)
    elif hasattr(parent, 'on_export_data'):
        parent.export_btn.clicked.connect(parent.on_export_data)
    parent.export_btn.setProperty("role", "secondary") 
    btn_row.addWidget(parent.export_btn)
    
    phenotype_layout.addLayout(btn_row)

    # Results Display
    parent.phenotype_display = QTextEdit()
    parent.phenotype_display.setObjectName("phenotypeDisplay")
    parent.phenotype_display.setReadOnly(True)
    parent.phenotype_display.setMinimumHeight(180)
    parent.phenotype_display.setPlaceholderText("Statistics will appear here...\n\nExample:\n• Count: 120\n• Mean Area: 45.2 μm²")
    parent.phenotype_display.setStyleSheet("""
        QTextEdit {
            background-color: #ffffff;
            border: 1px solid #cbd5e1;
            border-radius: 6px;
            font-family: "Consolas", "Courier New", monospace;
            font-size: 12px;
            line-height: 1.4;
            color: #1f2937;
            padding: 12px;
        }
        QTextEdit:focus {
            border: 1px solid #6366f1;
        }
    """)
    phenotype_layout.addWidget(parent.phenotype_display)

    return phenotype_group

