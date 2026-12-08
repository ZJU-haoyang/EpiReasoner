"""Compact entry points into the project and review workspace."""
from PyQt5.QtWidgets import QVBoxLayout, QHBoxLayout
from ui.localized_widgets import QPushButton
from ui.controls import NoWheelComboBox
from ui.phenotype_styles import card,text_label,STUDIO_STYLE


def create_project_panel(parent):
    panel=card();panel.setStyleSheet(STUDIO_STYLE);layout=QVBoxLayout(panel)
    layout.addWidget(text_label('Project & recovery','heading'))
    layout.addWidget(text_label('Keep images, raw masks, edits, calibration and analysis rules in one project.'))
    row=QHBoxLayout()
    for label,slot in [('Open Project',parent.review_manager.load),('Save Project',parent.review_manager.save),('Save As',lambda:parent.review_manager.save(True))]:
        button=QPushButton(label);button.clicked.connect(lambda checked=False,action=slot:action());row.addWidget(button)
    layout.addLayout(row);return panel


def create_review_panel(parent):
    panel=card();panel.setStyleSheet(STUDIO_STYLE);layout=QVBoxLayout(panel)
    layout.addWidget(text_label('Mask review & validation','heading'))
    parent.review_scope_combo=NoWheelComboBox()
    for title,scope in [('Current Image','current'),('Batch Folder','batch'),('Merged Large FOV','fov')]:parent.review_scope_combo.addItem(title,scope)
    layout.addWidget(parent.review_scope_combo)
    button=QPushButton('Open Review Workspace');button.setProperty('role','primary')
    button.clicked.connect(parent.review_manager.open);layout.addWidget(button)
    layout.addWidget(text_label('Edit instances · Review quality · Define ROI · Evaluate against labels'))
    return panel
