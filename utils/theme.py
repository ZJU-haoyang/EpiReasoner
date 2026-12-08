"""Theme the full widget tree, including legacy inline and timer-updated styles."""
import re
from PyQt5.QtCore import QObject, QEvent
from PyQt5.QtGui import QColor, QPalette
from PyQt5.QtWidgets import QApplication, QWidget
from utils.styles import get_global_stylesheet


def dark_inline_style(style):
    def declaration(match):
        prop, value = match.group(1), match.group(2)
        def color(match_color):
            c = QColor(match_color.group())
            if not c.isValid():
                return match_color.group()
            if prop.lower() in ('color', 'selection-color'):
                if c.lightness() < 165:
                    if c.saturation() < 90:
                        return '#e2e8f0'
                    c.setHsl(c.hslHue(), min(c.hslSaturation(), 180), 195)
            elif 'background' in prop.lower():
                if c.lightness() > 175:
                    if c.saturation() < 90 or c.lightness() > 248:
                        return '#172235' if c.lightness() > 240 else '#243247'
                    c.setHsl(c.hslHue(), min(c.hslSaturation(), 100), 55)
            elif 'border' in prop.lower() and c.lightness() > 150:
                return '#40516a'
            return c.name()
        value = re.sub(r'#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b', color, value)
        # Some controls use named white rather than a hexadecimal color.
        if 'background' in prop.lower():
            value = re.sub(r'\bwhite\b', '#172235', value, flags=re.I)
        return prop + ':' + value
    return re.sub(r'([\w-]+)\s*:\s*([^;{}]+)', declaration, style)


class ThemeController(QObject):
    def __init__(self, root):
        super().__init__(root)
        self.root = root
        self.dark = False
        self.busy = False
        self.light_palette = QApplication.style().standardPalette()
        QApplication.instance().installEventFilter(self)

    def _belongs(self, widget):
        parent = widget
        while parent is not None:
            if parent is self.root:
                return True
            parent = parent.parent()
        return False

    def _style_widget(self, widget):
        style = widget.styleSheet()
        previous = getattr(widget, '_theme_mapped_style', None)
        if style != previous:
            widget._theme_original_style = style
        original = getattr(widget, '_theme_original_style', style)
        mapped = dark_inline_style(original) if self.dark else original
        widget._theme_mapped_style = mapped
        if mapped != style:
            widget.setStyleSheet(mapped)

    def eventFilter(self, obj, event):
        if (not self.busy and isinstance(obj, QWidget) and obj is not self.root
                and event.type() in (QEvent.StyleChange, QEvent.Polish) and self._belongs(obj)):
            self.busy = True
            try:
                self._style_widget(obj)
            finally:
                self.busy = False
        return False

    def apply(self, dark):
        self.dark = bool(dark)
        self.busy = True
        try:
            palette = QPalette(self.light_palette)
            if self.dark:
                for role, color in [(QPalette.Window, '#0f172a'), (QPalette.Base, '#172235'),
                                    (QPalette.AlternateBase, '#243247'), (QPalette.Button, '#243247'),
                                    (QPalette.WindowText, '#e2e8f0'), (QPalette.Text, '#e2e8f0'),
                                    (QPalette.ButtonText, '#e2e8f0'), (QPalette.Highlight, '#4f46e5'),
                                    (QPalette.HighlightedText, '#ffffff'), (QPalette.ToolTipBase, '#243247'),
                                    (QPalette.ToolTipText, '#e2e8f0')]:
                    palette.setColor(role, QColor(color))
                palette.setColor(QPalette.Disabled, QPalette.Text, QColor('#94a3b8'))
            self.root.setPalette(palette)
            self.root.setStyleSheet(get_global_stylesheet(self.dark) + '''
                QToolTip { padding: 6px; border: 1px solid #64748b; }
                QComboBox QAbstractItemView { selection-background-color: #4f46e5;
                    selection-color: white; }
            ''')
            for widget in self.root.findChildren(QWidget):
                self._style_widget(widget)
        finally:
            self.busy = False
