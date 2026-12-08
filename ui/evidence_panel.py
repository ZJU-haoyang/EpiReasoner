"""Phenotype workspace shared by current-image, batch and merged-FOV analysis."""
from PyQt5.QtWidgets import QVBoxLayout, QHBoxLayout, QGridLayout
from ui.localized_widgets import QWidget, QPushButton
from ui.controls import NoWheelComboBox as QComboBox
from ui.phenotype_styles import STUDIO_STYLE, card, text_label, prediction_legend


def create_evidence_panel(parent):
    from core.phenotype_catalog import GEOMETRY_METRICS, METRIC_COLUMNS
    panel = QWidget()
    panel.setObjectName('phenotypeAnalysisPanel')
    panel.setStyleSheet(STUDIO_STYLE)
    layout = QVBoxLayout(panel)
    layout.setContentsMargins(12, 12, 12, 12)
    layout.setSpacing(12)
    source_group = card('hero')
    source_layout = QVBoxLayout(source_group)
    source_layout.setContentsMargins(14, 12, 14, 12)
    source_layout.setSpacing(7)
    source_layout.addWidget(text_label('EPIREASONER  /  PHENOTYPES', 'eyebrow'))
    source_layout.addWidget(text_label('Phenotype analysis', 'title'))
    source_layout.addWidget(text_label('Explore shape, structure and spatial organization.'))
    source_layout.addWidget(text_label('Analysis source', 'field'))
    parent.evidence_source_combo = QComboBox()
    for title, value in [('Current Image', 'current'),
                          ('Batch Folder', 'batch'),
                          ('Merged FOV', 'fov')]:
        parent.evidence_source_combo.addItem(title, value)
    source_layout.addWidget(parent.evidence_source_combo)
    source_layout.addWidget(text_label('Uses your segmentation, confidence threshold and calibration.'))
    layout.addWidget(source_group)
    overlays = card()
    overlay_layout = QVBoxLayout(overlays)
    overlay_layout.setContentsMargins(14, 12, 14, 12)
    overlay_layout.setSpacing(9)
    heading = QHBoxLayout()
    heading.addWidget(text_label('LIVE', 'badge', False))
    heading.addWidget(text_label('Image overlays', 'heading'), 1)
    overlay_layout.addLayout(heading)
    grid = QGridLayout()
    grid.setHorizontalSpacing(10)
    grid.addWidget(text_label('Metric labels', 'field'), 0, 0)
    grid.addWidget(text_label('Geometry overlay', 'field'), 0, 1)
    parent.metric_vis_combo = QComboBox()
    parent.metric_vis_combo.addItems(['None'] + list(METRIC_COLUMNS))
    parent.explain_metric_combo = QComboBox()
    parent.explain_metric_combo.addItem('None', None)
    for key, title, _ in GEOMETRY_METRICS:
        if key != '19_ECT_Fingerprint':
            parent.explain_metric_combo.addItem(title, key)
    parent.explain_metric_combo.setToolTip('Draws on the main image. The ECT fingerprint is available in the single-cell gallery.')
    for column, combo in enumerate((parent.metric_vis_combo, parent.explain_metric_combo)):
        combo.setMinimumWidth(0)
        combo.setMinimumContentsLength(8)
        combo.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        combo.currentTextChanged.connect(lambda _text,control=combo:control.setToolTip(control.sourceCurrentText()))
        grid.addWidget(combo, 1, column)
        grid.setColumnStretch(column, 1)
    overlay_layout.addLayout(grid)
    parent.metric_explanation_label = text_label('Select a metric to explore its meaning on the main image.')
    overlay_layout.addWidget(parent.metric_explanation_label)
    layout.addWidget(overlays)
    for number, kind, title, description in [
        ('01', 'geometry', 'Single-Cell Geometry', '20 geometric views per cell, from shape to structural fingerprints.'),
        ('02', 'spatial', 'Population Spatial Analysis', 'Spacing rules, cell junctions and stoma-aperture matching.'),
    ]:
        group = card()
        group_layout = QVBoxLayout(group)
        group_layout.setContentsMargins(14, 12, 14, 12)
        group_layout.setSpacing(9)
        heading = QHBoxLayout()
        heading.addWidget(text_label(number, 'badge', False))
        heading.addWidget(text_label(title, 'heading'), 1)
        group_layout.addLayout(heading)
        group_layout.addWidget(text_label(description))
        if kind == 'spatial':
            group_layout.addWidget(prediction_legend())
        row = QHBoxLayout()
        row.setSpacing(8)
        analyze = QPushButton('Analyze')
        analyze.setProperty('role', 'primary')
        analyze.clicked.connect(lambda checked=False, k=kind: parent.evidence_manager.start(k))
        view = QPushButton('Visualize')
        view.setProperty('role', 'secondary')
        view.setEnabled(False)
        view.clicked.connect(lambda checked=False, k=kind: parent.evidence_manager.show_result(k))
        setattr(parent, kind + '_analyze_btn', analyze)
        setattr(parent, kind + '_visualize_btn', view)
        row.addWidget(analyze, 1)
        row.addWidget(view, 1)
        group_layout.addLayout(row)
        status = text_label('Not analyzed', 'status')
        setattr(parent, kind + '_evidence_status', status)
        group_layout.addWidget(status)
        layout.addWidget(group)
    parent.evidence_source_combo.currentIndexChanged.connect(parent.evidence_manager.refresh_buttons)
    return panel
