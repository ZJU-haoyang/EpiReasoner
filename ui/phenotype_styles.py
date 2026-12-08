"""Shared cards and typography for the phenotype workspace and galleries."""
from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QFrame, QHBoxLayout
from ui.localized_widgets import QLabel
from core.prediction_palette import CATEGORY_RGB


STUDIO_STYLE = '''
    QWidget#phenotypeAnalysisPanel, QDialog#phenotypeGallery { background: #f5f7fb; }
    QFrame[role="card"], QFrame[role="imageCard"] {
        background: #ffffff; border: 1px solid #dce3ef; border-radius: 12px;
    }
    QFrame[role="hero"] {
        background: #eef2ff; border: 1px solid #dce2ff; border-radius: 12px;
        border-left: 4px solid #6366f1;
    }
    QLabel { background: transparent; border: none; color: #334155; }
    QLabel[role="title"] { font-size: 19px; font-weight: 700; color: #172554; }
    QLabel[role="heading"] { font-size: 14px; font-weight: 700; color: #1e293b; }
    QLabel[role="caption"] { font-size: 12px; color: #64748b; }
    QLabel[role="field"] { font-size: 12px; font-weight: 600; color: #475569; }
    QLabel[role="eyebrow"] { font-size: 10px; font-weight: 700; color: #6366f1; }
    QLabel[role="badge"] {
        background: #e0e7ff; color: #4338ca; border-radius: 7px;
        font-size: 11px; font-weight: 700; padding: 5px 7px;
    }
    QLabel[role="status"] {
        background: #f1f5f9; color: #64748b; border-radius: 6px;
        padding: 6px 8px; font-size: 11px;
    }
    QComboBox {
        background: #ffffff; color: #334155; border: 1px solid #d5deeb;
        border-radius: 7px; padding: 7px 28px 7px 10px; min-height: 18px;
        font-size: 12px;
    }
    QComboBox:hover { border-color: #a5b4fc; }
    QComboBox:focus { border-color: #6366f1; }
    QComboBox::drop-down { border: none; width: 25px; }
    QComboBox QAbstractItemView {
        background: #ffffff; color: #334155; padding: 4px;
        selection-background-color: #e0e7ff; selection-color: #312e81;
    }
    QPushButton {
        background: #ffffff; color: #475569; border: 1px solid #d5deeb;
        border-radius: 7px; padding: 8px 12px; min-height: 18px; font-weight: 600;
    }
    QPushButton:hover { background: #f1f5f9; border-color: #a5b4fc; }
    QPushButton[role="primary"] { background: #4f46e5; color: #ffffff; border-color: #4f46e5; }
    QPushButton[role="primary"]:hover { background: #4338ca; border-color: #4338ca; }
    QPushButton[role="secondary"] { background: #eef2ff; color: #4338ca; border-color: #c7d2fe; }
    QPushButton[role="secondary"]:hover { background: #e0e7ff; }
    QPushButton:disabled, QPushButton[role="primary"]:disabled, QPushButton[role="secondary"]:disabled {
        background: #f1f5f9; color: #94a3b8; border-color: #e2e8f0;
    }
    QTextBrowser { background: #ffffff; color: #475569; border: none; padding: 8px; font-size: 12px; }
    QTabWidget::pane { border: none; background: transparent; }
    QTabBar::tab { background: #f1f5f9; color: #64748b; padding: 7px 14px; border: none; }
    QTabBar::tab:selected { background: #e0e7ff; color: #4338ca; font-weight: 600; }
    QSplitter::handle { background: #edf1f7; }
'''


def card(role='card'):
    frame = QFrame()
    frame.setProperty('role', role)
    return frame


def text_label(text, role='caption', wrap=True):
    label = QLabel(text)
    label.setTextFormat(Qt.PlainText)
    label.setProperty('role', role)
    label.setWordWrap(wrap)
    return label


def prediction_legend():
    """A compact key outside the image; no class text is painted onto cells."""
    frame = QFrame()
    frame.setObjectName('predictionLegend')
    frame.setStyleSheet('QFrame#predictionLegend { background: transparent; border: none; }')
    layout = QHBoxLayout(frame)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(6)
    for title, rgb in [('Stomata', CATEGORY_RGB['stoma']), ('Apertures', CATEGORY_RGB['area']),
                       ('Cells: instance colors', (156, 141, 208))]:
        swatch = QLabel()
        swatch.setFixedSize(9, 9)
        swatch.setStyleSheet('background: #%02x%02x%02x; border-radius: 3px;' % rgb)
        layout.addWidget(swatch)
        layout.addWidget(text_label(title, wrap=False))
    layout.addStretch()
    return frame
