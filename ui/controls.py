"""Selection controls that do not consume incidental sidebar scrolling."""
from PyQt5.QtCore import Qt, QPointF
from PyQt5.QtGui import QPainter, QPen, QPolygonF, QPalette
from PyQt5.QtWidgets import QStyle, QStylePainter, QStyleOptionComboBox
from ui.localized_widgets import QComboBox


class NoWheelComboBox(QComboBox):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFocusPolicy(Qt.StrongFocus)

    def wheelEvent(self, event):
        # The open popup's item view keeps its own normal wheel scrolling.
        event.ignore()

    def paintEvent(self, event):
        # Legacy inline QSS removes the native arrow. Draw a palette-aware
        # chevron explicitly so the control still reads as a dropdown.
        option = QStyleOptionComboBox()
        self.initStyleOption(option)
        painter = QStylePainter(self)
        option.subControls &= ~QStyle.SC_ComboBoxArrow
        painter.drawComplexControl(QStyle.CC_ComboBox, option)
        painter.drawControl(QStyle.CE_ComboBoxLabel, option)
        rect = self.style().subControlRect(QStyle.CC_ComboBox, option, QStyle.SC_ComboBoxArrow, self)
        center = rect.center()
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(QPen(option.palette.color(QPalette.ButtonText), 1.6))
        painter.drawPolyline(QPolygonF([QPointF(center.x()-4, center.y()-2),
                                       QPointF(center.x(), center.y()+2),
                                       QPointF(center.x()+4, center.y()-2)]))
