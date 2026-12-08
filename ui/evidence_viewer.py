"""Browse cached, original-resolution white-background evidence PNGs."""
from datetime import datetime
from pathlib import Path
import shutil

from PyQt5.QtCore import Qt, QThread, pyqtSignal, QPointF, QTimer
from PyQt5.QtGui import QImage, QPixmap, QPainter, QPen, QColor, QPolygonF
from PyQt5.QtWidgets import QVBoxLayout, QHBoxLayout, QGraphicsView, QGraphicsScene, QSplitter, QGridLayout
from ui.localized_widgets import QDialog, QComboBox, QLabel, QPushButton, QTextBrowser, QFileDialog, QMessageBox, QProgressDialog, QWidget, QTabWidget
from ui.controls import NoWheelComboBox as QComboBox
from ui.phenotype_styles import STUDIO_STYLE, card, text_label, prediction_legend
from core.prediction_palette import CATEGORY_RGB

from core.evidence_analysis import CATEGORY_NAMES


class ImageView(QGraphicsView):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setScene(QGraphicsScene(self))
        self.setDragMode(QGraphicsView.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.AnchorViewCenter)
        self.setAlignment(Qt.AlignCenter)
        self.setRenderHint(QPainter.SmoothPixmapTransform)
        self.setStyleSheet('background: #edf1f7; border: none;')

    def wheelEvent(self, event):
        scale = self.transform().m11()
        factor = 1.2 if event.angleDelta().y() > 0 else 1/1.2
        if 0.02 <= scale*factor <= 32:
            self.scale(factor, factor)
        event.accept()

    def fit(self):
        if not self.scene().sceneRect().isEmpty():
            self.fitInView(self.scene().sceneRect(), Qt.KeepAspectRatio)


class ExportWorker(QThread):
    progress = pyqtSignal(int)
    succeeded = pyqtSignal(str)
    failed = pyqtSignal(str)

    def __init__(self, result, parent_dir, parent=None):
        super().__init__(parent)
        self.result = result
        self.parent_dir = Path(parent_dir)

    def run(self):
        target = self.parent_dir / ('EpiReasoner_' + self.result.kind + '_' + datetime.now().strftime('%Y%m%d_%H%M%S_%f'))
        try:
            files = [p for p in self.result.root.rglob('*') if p.is_file()]
            target.mkdir()
            for index, source in enumerate(files):
                destination = target / source.relative_to(self.result.root)
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, destination)
                self.progress.emit(int((index+1)*100/max(1, len(files))))
            self.succeeded.emit(str(target))
        except Exception as error:
            self.failed.emit(f'{error}\nCopied files were retained in: {target}')


class EvidenceViewer(QDialog):
    def __init__(self, result, parent=None):
        super().__init__(parent)
        self.result = result
        self.current_panel = None
        self.current_image = None
        self.export_worker = None
        self.setObjectName('phenotypeGallery')
        self.setStyleSheet(STUDIO_STYLE)
        self.setWindowTitle('Single-Cell Geometry Gallery' if result.kind == 'geometry' else 'Population Spatial Analysis Gallery')
        self.resize(1400, 900)
        self.setAttribute(Qt.WA_DeleteOnClose)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)
        header = card('hero')
        header_row = QHBoxLayout(header)
        header_row.setContentsMargins(14, 9, 14, 9)
        titles = QVBoxLayout()
        titles.setSpacing(3)
        titles.addWidget(text_label('Single-cell geometry' if result.kind == 'geometry' else 'Population spatial analysis', 'title'))
        titles.addWidget(text_label('EpiReasoner  /  Compare segmentation with quantitative evidence'))
        header_row.addLayout(titles, 1)
        image_count = len(set(p.frame for p in result.panels))
        header_row.addWidget(text_label(f'{image_count} {"image" if image_count == 1 else "images"}  ·  {len(result.panels)} views', 'badge', False))
        layout.addWidget(header)
        filters = card()
        filter_layout = QVBoxLayout(filters)
        filter_layout.setContentsMargins(12, 10, 12, 10)
        filter_layout.setSpacing(6)
        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(5)
        for column, (name, label) in enumerate([('frame', 'Image'), ('category', 'Class'), ('instance', 'Target'), ('metric', 'Metric')]):
            grid.addWidget(text_label(label, 'field'), 0, column)
            combo = QComboBox()
            combo.setMinimumContentsLength(12)
            combo.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
            combo.setMinimumWidth(0)
            combo.currentTextChanged.connect(lambda _text,control=combo:control.setToolTip(control.sourceCurrentText()))
            setattr(self, name + '_combo', combo)
            grid.addWidget(combo, 1, column)
            grid.setColumnStretch(column, 3 if name in ('frame', 'metric') else 2)
        filter_layout.addLayout(grid)
        self.target_hint = text_label('Choose an image, target and metric. Cell IDs remain in the selectors; images stay free of text labels.')
        filter_layout.addWidget(self.target_hint)
        layout.addWidget(filters)
        self.view_mode_combo = QComboBox()
        self.view_mode_combo.addItem('White-background Evidence', 'white')
        self.view_mode_combo.addItem('Original Image Overlay', 'image')
        self.view_mode_combo.setMinimumContentsLength(18)
        self.view_mode_combo.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.view_mode_combo.currentIndexChanged.connect(self._show_panel)
        splitter = QSplitter(Qt.Vertical)
        splitter.setChildrenCollapsible(False)
        images = QSplitter(Qt.Horizontal)
        images.setChildrenCollapsible(False)
        images.setHandleWidth(10)
        self.view = ImageView()
        evidence = card('imageCard')
        evidence_layout = QVBoxLayout(evidence)
        evidence_layout.setContentsMargins(12, 10, 12, 8)
        evidence_layout.setSpacing(6)
        evidence_layout.addWidget(text_label('Metric evidence', 'heading'))
        self.evidence_label = text_label('White-background evidence')
        self.evidence_label.setMinimumHeight(32)
        evidence_layout.addWidget(self.evidence_label)
        evidence_layout.addWidget(self.view, 1)
        evidence_note = text_label('Original rendering preserved · Export at native resolution\nWheel to zoom · Drag to pan')
        evidence_note.setMinimumHeight(40)
        evidence_layout.addWidget(evidence_note)
        context = card('imageCard')
        context_layout = QVBoxLayout(context)
        context_layout.setContentsMargins(12, 10, 12, 8)
        context_layout.setSpacing(6)
        context_layout.addWidget(text_label('Image reference', 'heading'))
        self.context_label = text_label('Original image location')
        self.context_label.setMinimumHeight(32)
        self.context_view = ImageView()
        context_layout.addWidget(self.context_label)
        context_layout.addWidget(self.context_view, 1)
        footer = QWidget()
        footer.setStyleSheet('background: transparent;')
        footer.setMinimumHeight(40)
        footer_layout = QVBoxLayout(footer)
        footer_layout.setContentsMargins(0, 0, 0, 0)
        footer_layout.setSpacing(3)
        self.context_note = text_label('Dashed rectangle: selected evidence crop.')
        self.mask_legend = prediction_legend()
        footer_layout.addWidget(self.context_note)
        footer_layout.addWidget(self.mask_legend)
        context_layout.addWidget(footer)
        images.addWidget(context)
        images.addWidget(evidence)
        images.setSizes([650, 650])
        self.details = QTextBrowser()
        self.summary_details = QTextBrowser()
        info = card()
        info_layout = QVBoxLayout(info)
        info_layout.setContentsMargins(6, 5, 6, 5)
        self.details_tabs = QTabWidget()
        self.details_tabs.setDocumentMode(True)
        self.details_tabs.addTab(self.details, 'Interpretation')
        self.details_tabs.addTab(self.summary_details, 'Measurements and notes')
        info_layout.addWidget(self.details_tabs)
        info.setMinimumHeight(90)
        info.setMaximumHeight(230)
        splitter.addWidget(images)
        splitter.addWidget(info)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 0)
        splitter.setSizes([600, 160])
        layout.addWidget(splitter, 1)
        toolbar = card()
        tools = QHBoxLayout(toolbar)
        tools.setContentsMargins(10, 8, 10, 8)
        tools.setSpacing(8)
        tools.addWidget(text_label('View', 'field', False))
        tools.addWidget(self.view_mode_combo)
        for name, title, handler in [('fit', 'Fit both', self.fit_views), ('actual', '100%', self.actual_size_views),
                               ('export_current', 'Export PNG', self.export_current), ('export_all', 'Export all results', self.export_all)]:
            button = QPushButton(title)
            button.setProperty('role', 'primary' if name == 'export_all' else 'secondary' if name == 'export_current' else 'tool')
            button.clicked.connect(handler)
            setattr(self, name + '_btn', button)
            tools.addWidget(button)
        tools.addStretch()
        self.dimensions = text_label('', 'caption', False)
        self.dimensions.setMinimumWidth(100)
        self.dimensions.setMaximumWidth(170)
        tools.addWidget(self.dimensions)
        layout.addWidget(toolbar)
        self.frame_combo.currentIndexChanged.connect(self._categories)
        self.category_combo.currentIndexChanged.connect(self._instances)
        self.instance_combo.currentIndexChanged.connect(self._metrics)
        self.metric_combo.currentIndexChanged.connect(self._show_panel)
        self._fill(self.frame_combo, [(n, n) for n in dict.fromkeys(p.frame for p in result.panels)])
        self._categories()
        self.export_current_btn.setEnabled(self.current_panel is not None)
        if not result.panels:
            self.details.setPlainText(self._summary_text() + '\n\nNo drawable instances. Analysis tables can still be exported.')
            self.summary_details.setPlainText(self._summary_text())

    @staticmethod
    def _fill(combo, items):
        combo.blockSignals(True)
        combo.clear()
        for title, data in items:
            combo.addItem(title, data)
        combo.blockSignals(False)
        combo.setToolTip(combo.sourceCurrentText())

    def _filtered(self):
        return [p for p in self.result.panels if p.frame == self.frame_combo.currentData()]

    def _categories(self, *args):
        categories = dict.fromkeys(p.category for p in self._filtered())
        self._fill(self.category_combo, [(CATEGORY_NAMES.get(c, 'Field Maps and Matched Stomata'), c) for c in categories])
        self._instances()

    def _instances(self, *args):
        instances = {}
        for p in self._filtered():
            if p.category == self.category_combo.currentData():
                instances.setdefault(p.instance_id, p.target_label or (
                    'Entire image - field maps' if p.instance_id == 0 else f'Cell #{p.instance_id}'))
        self._fill(self.instance_combo, [(label, i) for i, label in instances.items()])
        self.instance_combo.setToolTip('IDs refer to segmented cells within each class. Confidence filtering can leave gaps in the numbering.')
        self._metrics()

    def _metrics(self, *args):
        self.candidates = [p for p in self._filtered()
                           if p.category == self.category_combo.currentData()
                           and p.instance_id == self.instance_combo.currentData()]
        self._fill(self.metric_combo, [(p.title, i) for i, p in enumerate(self.candidates)])
        self._show_panel()

    def _summary_text(self):
        rows = [r for r in self.result.summaries if r['image'] == self.frame_combo.currentData()]
        if not rows:
            rows = self.result.summaries
        text = '\n'.join(f'{k}: {v}' for row in rows for k, v in row.items())
        warnings = self.result.warnings
        if warnings:
            text += '\n\nAnalysis Notes:\n' + '\n'.join(warnings[:50])
            if len(warnings) > 50:
                text += f'\n{len(warnings)-50} additional notes. See the exported manifest.json for the complete record.'
        return text

    def _show_panel(self, *args):
        index = self.metric_combo.currentData()
        if index is None:
            return
        panel = self.candidates[index]
        has_overlay = panel.overlay_path is not None
        self.view_mode_combo.setEnabled(has_overlay)
        if not has_overlay:
            self.view_mode_combo.blockSignals(True)
            self.view_mode_combo.setCurrentIndex(0)
            self.view_mode_combo.blockSignals(False)
            self.view_mode_combo.setToolTip('The ECT fingerprint has no image coordinates.'
                if panel.metric == '19_ECT_Fingerprint' else 'The original image is unavailable for this result.')
        else:
            self.view_mode_combo.setToolTip('Switch backgrounds without changing the selected metric or target.')
        self.current_path = panel.overlay_path if self.view_mode_combo.currentData() == 'image' else panel.path
        image = QImage(str(self.current_path))
        if image.isNull():
            self.details.setPlainText('Cannot read the cached image. Run the analysis again.')
            return
        self.current_panel = panel
        self.current_image = image
        scene = self.view.scene()
        scene.clear()
        scene.addPixmap(QPixmap.fromImage(image))
        scene.setSceneRect(0, 0, image.width(), image.height())
        self.view.fit()
        self._show_context(panel)
        self.dimensions.setText(f'{image.width()} × {image.height()} px')
        self.evidence_label.setText(panel.title + '\n' + ('Original image overlay' if self.view_mode_combo.currentData() == 'image' else 'White-background evidence'))
        self.details.setPlainText(panel.title + '\nTarget: ' + self.instance_combo.sourceCurrentText() +
                                 '\n\n' + panel.insight)
        self.summary_details.setPlainText(self._summary_text())

    def _show_context(self, panel):
        scene = self.context_view.scene()
        scene.clear()
        field_map = panel.category == 'global' and panel.instance_id == 0
        self.context_image_path = panel.prediction_path if field_map and panel.prediction_path else panel.context_path
        image = QImage(str(self.context_image_path)) if self.context_image_path else QImage()
        if image.isNull():
            self.context_label.setText('Location reference unavailable. Run the analysis again.')
            return
        scene.addPixmap(QPixmap.fromImage(image))
        colors = {'stoma': QColor(*CATEGORY_RGB['stoma']), 'area': QColor(*CATEGORY_RGB['area']),
                  'pavement-cell': QColor('#a78bda')}
        for contour in ([] if field_map else panel.target_contours):
            color = QColor(colors[contour['category']])
            pen = QPen(color, 2)
            pen.setCosmetic(True)
            points = [QPointF(*p) for p in contour['points']]
            scene.addPolygon(QPolygonF(points), pen)
        x0, y0, x1, y1 = panel.roi_bounds
        if not field_map:
            pen = QPen(QColor('#ff5c5c'), 2, Qt.DashLine)
            pen.setCosmetic(True)
            scene.addRect(x0, y0, x1-x0, y1-y0, pen)
        self.context_note.setText('Fixed class colors · Pavement cells colored by instance' if field_map
                                  else 'Dashed rectangle: selected evidence crop.')
        self.mask_legend.setVisible(field_map)
        scene.setSceneRect(0, 0, image.width(), image.height())
        source = 'Original image' if panel.context_is_original else 'Segmentation overview (original unavailable)'
        if field_map:
            source = 'Original image + prediction masks' if panel.context_is_original else 'Prediction masks (original unavailable)'
        self.context_label.setText(f'{source} · Target location\n'
                                   f'x={x0}, y={y0}, width={x1-x0}, height={y1-y0} px '
                                   '(origin: top left)')
        self.context_view.fit()

    def fit_views(self):
        self.view.fit()
        self.context_view.fit()

    def actual_size_views(self):
        for view in (self.context_view, self.view):
            view.resetTransform()
            view.centerOn(view.sceneRect().center())

    def select_metric(self, metric_id):
        if metric_id is None:
            return
        for index, panel in enumerate(self.candidates):
            if panel.metric == metric_id:
                self.metric_combo.setCurrentIndex(index)
                return

    def showEvent(self, event):
        super().showEvent(event)
        self.fit_views()
        QTimer.singleShot(0, self.fit_views)

    def export_current(self):
        if self.current_panel is None:
            return
        path, _ = QFileDialog.getSaveFileName(self, 'Export Original-Resolution PNG', self.current_path.name, 'PNG (*.png)')
        if path:
            if not path.lower().endswith('.png'):
                path += '.png'
            try:
                shutil.copy2(self.current_path, path)
                self._export_success(path)
            except OSError as error:
                QMessageBox.warning(self, 'Export Failed', str(error))

    def export_all(self):
        if self.export_worker:
            return
        destination = QFileDialog.getExistingDirectory(self, 'Select Export Directory (a new results folder will be created)')
        if not destination:
            return
        self.export_progress = QProgressDialog('Exporting...', None, 0, 100, self)
        self.export_progress.setWindowModality(Qt.WindowModal)
        self.export_progress.setMinimumDuration(0)
        self.export_worker = ExportWorker(self.result, destination, self)
        self.export_worker.progress.connect(self.export_progress.setValue)
        self.export_worker.succeeded.connect(self._export_success)
        self.export_worker.failed.connect(lambda text: QMessageBox.warning(self, 'Export Failed', text))
        self.export_worker.finished.connect(self._export_finished)
        self.export_progress.show()
        self.export_worker.start()

    def _export_success(self, path):
        self.dimensions.setText('Export complete')
        self.dimensions.setToolTip(path)

    def _export_finished(self):
        self.export_progress.close()
        self.export_worker.deleteLater()
        self.export_worker = None

    def closeEvent(self, event):
        if self.export_worker is not None:
            event.ignore()
            return
        super().closeEvent(event)
